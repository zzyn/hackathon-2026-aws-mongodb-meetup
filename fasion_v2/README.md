---
title: Hackathons
emoji: 🌍
colorFrom: indigo
colorTo: purple
sdk: gradio
sdk_version: 6.22.0
python_version: '3.12'
app_file: app.py
pinned: false
license: apache-2.0
short_description: Fashion shopping guide — LangGraph + MongoDB Atlas + Voyage
---

# Shopping Guide AI — v2

A fashion **shopping-guide AI** built on **LangGraph + MongoDB Atlas + Voyage AI**.
You describe what you want, it searches the product catalog, you tick the products
you like, and you place an order.

## What it does

- ✅ Natural-language product search (hybrid `$rankFusion`: vector 0.7 + text 0.3)
- ✅ Voyage AI embeddings (`voyage-3.5`) + reranking (`rerank-2`)
- ✅ Learned preferences: after each order the LLM distills preference facts into
  `users.preferences` (plain MongoDB, no Mem0) and uses them to enrich later searches
- ✅ Regional trending (`$geoNear` on users + `$lookup` on orders)
- ✅ Select products from the results and check out (orders saved to MongoDB)

## What it does NOT do (removed)

- ❌ Outfit generation + AI outfit images (no Gemini, no OpenAI image/vision calls)
- ❌ Virtual try-on
- ❌ Video upload & video search
- ❌ Mem0 long-term memory (its extra search indexes don't fit the Atlas M0 tier)

## LLM

The chat LLM is only used for light work: extracting search keywords and
filters, detecting "trending near me" intent, and distilling preferences.
Pick the provider with `LLM_PROVIDER` in `.env`:

| `LLM_PROVIDER` | Model | Settings |
|----------------|-------|----------|
| `deepseek` | `deepseek-chat` via DeepSeek's OpenAI-compatible API | `DEEPSEEK_API_KEY`, `DEEPSEEK_MODEL`, `DEEPSEEK_BASE_URL` |
| `cloudflare` | Workers AI, default `@cf/meta/llama-3.3-70b-instruct-fp8-fast` (free daily allowance) | `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_MODEL` |
| `azure` (default) | Azure OpenAI GPT-4o | `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT` |

## Architecture (modular)

| File            | Responsibility |
|-----------------|----------------|
| `config.py`     | Env-var configuration (incl. `LLM_PROVIDER` switch) |
| `clients.py`    | Singleton clients: MongoDB, Voyage, chat LLM (DeepSeek or Azure) |
| `db.py`         | Profiles, geocoding (OpenStreetMap Nominatim), orders, sessions |
| `memory.py`     | LLM preference extraction → `users.preferences` |
| `search.py`     | LLM extractors, embeddings, hybrid search, rerank, geo trending |
| `agents.py`     | LangGraph `discover` node + `checkout_agent` + workflow |
| `formatters.py` | HTML formatters for the Gradio UI |
| `ui.py`         | Gradio Blocks UI + streaming handlers |
| `app.py`        | Entry point: FastAPI + uvicorn locally, `demo.launch()` on HF Spaces |

## LangGraph workflow

```
[ENTRY] → discover → END
checkout_agent is invoked directly by the "Place Order" button.
```

## Data / MongoDB

Database `fashion_db` (demo bundle `fashion_demo_data.tar.gz`, ~400 MB of data,
fits the Atlas M0 free tier):
- `products`: 30,028 items, each with a 1024-dim Voyage `embedding`
- `users` (with `location_geo`), `orders`
- `checkpoints_v2` (+ writes): LangGraph state, created automatically by the app

Required indexes (`../workshop/create_indexes.py` creates all three):
- `vector_index`: Atlas Vector Search on `products.embedding`
- `default`: Atlas Search full-text on `products`
- `location_geo_2dsphere`: on `users.location_geo`

Either use an **Atlas cluster** (`mongodb+srv://...`) or a **local container**
with Atlas Search support (no TLS is used for non-`+srv` URIs):

```bash
docker run -d --name fashion-atlas-local -p 27017:27017 mongodb/mongodb-atlas-local:latest
# MONGODB_URI=mongodb://localhost:27017/?directConnection=true
```

Load the data and build the indexes (see `../WORKSHOP_SETUP.md` for details):

```bash
tar -xzf fashion_demo_data.tar.gz          # → ./demo_dump/
mongorestore --uri="$MONGODB_URI" --gzip --nsInclude="fashion_db.*" ./demo_dump
venv/bin/python ../workshop/create_indexes.py  # waits until the search indexes are READY
```

## Run

```bash
# from the fasion_v2 directory
python3 -m venv venv
venv/bin/pip install -r requirements.txt
cp .env.example .env                       # fill in MONGODB_URI, VOYAGE_API_KEY, LLM settings
venv/bin/python app.py
# open http://localhost:7861/
```

Or with Docker:

```bash
docker build -t shopping-guide-v2 .
docker run -p 8080:8080 --env-file .env shopping-guide-v2
```

## Deploy to Hugging Face Spaces

The YAML header at the top of this file is the Space config (Gradio SDK, no
Docker). Upload the contents of this `fasion_v2/` directory as the Space root —
never `.env`, `venv/` or `__pycache__/`.

Set these as Space **Secrets** (Settings → Variables and secrets):

| Secret | Value |
|--------|-------|
| `MONGODB_URI` | Atlas connection string (`mongodb+srv://...`) |
| `DB_NAME` | `fashion_db` |
| `VOYAGE_API_KEY` | Voyage AI key |
| `LLM_PROVIDER` | `deepseek`, `cloudflare` or `azure` |
| `DEEPSEEK_API_KEY` | DeepSeek key |
| `DEEPSEEK_MODEL` | `deepseek-chat` |
| `CLOUDFLARE_ACCOUNT_ID` / `CLOUDFLARE_API_TOKEN` | only for `cloudflare` (token needs the Workers AI permission) |

On Spaces (`SPACE_ID` is set) `app.py` calls `demo.launch()` on port 7860
instead of starting uvicorn. On ZeroGPU hardware it also registers a no-op
`@spaces.GPU` function, which ZeroGPU requires at startup; the app needs no GPU.
Atlas Network Access must allow the Space (e.g. `0.0.0.0/0`).

## Usage

1. Enter a **User ID** (e.g. `user_101`).
2. Type a request (e.g. *"I need formal business attire for office meetings"*).
3. Click **① Search Products**.
4. In **🛒 Select products to buy**, tick the items you want.
5. Click **② Place Order**.

Try regional trends: *"What are people near me buying?"* (requires the user to have
`location_geo`, which is auto-geocoded on first load).
