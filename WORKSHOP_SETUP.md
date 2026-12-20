# Fashion AI — Workshop Setup Guide

Run the **Fashion AI shopping-guide agent** on your own machine, backed by your
own free MongoDB Atlas cluster.

**Stack:** LangGraph · MongoDB Atlas (Vector + full-text search) · Voyage AI
(embeddings + rerank) · a chat LLM — **Cloudflare Workers AI** (free, recommended),
DeepSeek or Azure OpenAI. The app lives in `fasion_v2/`.
Preferences are learned by the LLM and stored in `users.preferences` (no Mem0),
so the app only needs **2 Atlas Search indexes** — fits the M0 free tier.

You will:
1. Create a free MongoDB Atlas cluster
2. Get API keys: Voyage AI + Cloudflare Workers AI (both have free tiers)
3. Clone this repo & install dependencies
4. Download the demo data & restore it into your cluster
5. Create the search indexes
6. Configure `.env` and run the app

> ⏱️ Budget ~20–30 minutes. The data download (~160 MB) and the index build
> (1–3 min) are the slowest parts.

---

## Step 0 — Prerequisites

Install these first:

- **Python 3.11 or 3.12**  → https://www.python.org/downloads/
- **git**
- **MongoDB Database Tools** (`mongorestore`):

  | OS | Command |
  |----|---------|
  | macOS | `brew install mongodb-database-tools` |
  | Windows | `winget install MongoDB.DatabaseTools` |
  | Linux | Download `.deb`/`.tgz` from https://www.mongodb.com/try/download/database-tools |

  Verify: `mongorestore --version`

---

## Step 1 — Create a free Atlas cluster

1. Register: https://www.mongodb.com/cloud/atlas/register
2. Create a **M0 (Free)** cluster — pick a region near you.
3. **Database Access** → *Add New Database User* → set a username + password (remember them).
4. **Network Access** → *Add IP Address* → **Allow Access from Anywhere** (`0.0.0.0/0`).
   *(Convenient for the workshop; restrict it in production.)*
5. **Connect** → **Drivers** → copy the connection string. It looks like:
   ```
   mongodb+srv://<user>:<password>@<cluster>.xxxxx.mongodb.net/
   ```
   Replace `<user>`/`<password>` with the ones from step 3.

> 💡 **No Atlas account / offline?** Run Atlas locally in Docker instead — it
> supports Vector Search and Atlas Search too:
> ```bash
> docker run -d --name fashion-atlas-local -p 27017:27017 mongodb/mongodb-atlas-local:latest
> ```
> Then use `mongodb://localhost:27017/?directConnection=true` wherever this guide
> says "your Atlas connection string".

---

## Step 2 — Get API keys

### Voyage AI (embeddings + rerank)

1. Register: https://www.voyageai.com
2. Create an API key (free tier is plenty for the workshop).

### Cloudflare Workers AI (chat LLM, free daily allowance)

The LLM only does light work (extract search keywords/filters, detect "trending
near me", learn preferences), so the free tier is enough.

1. Sign up / log in: https://dash.cloudflare.com
2. Your **Account ID** is the hex string in the dashboard URL:
   `dash.cloudflare.com/<account-id>/...`
3. Profile → **API Tokens** → **Create Token** → pick the **Workers AI** template
   (Workers AI Read + Write).
   - Expiration: e.g. 90 days.
   - **Leave "Client IP address filtering" empty.**
4. **Create Token** and copy it — it's shown only once.

> Prefer another LLM? Set `LLM_PROVIDER=deepseek` with a `DEEPSEEK_API_KEY`
> (https://platform.deepseek.com, paid but cheap), or `LLM_PROVIDER=azure` with
> `AZURE_OPENAI_API_KEY` + `AZURE_OPENAI_ENDPOINT`.

---

## Step 3 — Clone the repo & install dependencies

```bash
git clone https://github.com/zzyn/hackathon-2026-aws-mongodb-meetup.git
cd hackathon-2026-aws-mongodb-meetup/fasion_v2

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

---

## Step 4 — Download the demo data & restore it

1. **Download** the data bundle `fashion_demo_data.tar.gz` (~160 MB) into the
   repo root, from either mirror:

   ```bash
   cd ..                          # back to repo root

   # GitHub release
   curl -L -o fashion_demo_data.tar.gz \
     https://github.com/zzyn/hackathon-2026-aws-mongodb-meetup/releases/download/data-v1/fashion_demo_data.tar.gz

   # …or Hugging Face
   curl -L -o fashion_demo_data.tar.gz \
     https://huggingface.co/datasets/zongyinzou/hackathon-2026-mongodb-meetup-data/resolve/main/fashion_demo_data.tar.gz
   ```

   Optional integrity check (`shasum -a 256` on macOS, `sha256sum` on Linux):
   `5ce7a3dff2f75e62d360a535690e7ddd26aa181c4ea22d1df6cb889e223fe855`

2. **Unpack** it:

   ```bash
   tar -xzf fashion_demo_data.tar.gz   # creates ./demo_dump/
   ```

3. **Restore** into YOUR Atlas cluster (use your own connection string):

   ```bash
   mongorestore \
     --uri="mongodb+srv://<user>:<password>@<cluster>.xxxxx.mongodb.net/" \
     --gzip \
     --nsInclude="fashion_db.*" \
     ./demo_dump
   ```

   This loads 3 collections: `products` (~30k items), `users`, `orders`.

> ℹ️ `checkpoints_v2` is **not** in the bundle — the app (LangGraph) creates it
> automatically on first use. There is no `fashion_memories` collection (no Mem0).

---

## Step 5 — Create the search indexes

`mongorestore` restores **data only** — Atlas Search / Vector indexes must be
created separately. From the repo root:

```bash
# fill MONGODB_URI in fasion_v2/.env first (Step 6 shows how), OR set it inline:
python workshop/create_indexes.py
```

This creates and waits for:
- `vector_index` (Vector Search, 1024-dim) on `products.embedding`
- `default` (full-text) on `products`
- `2dsphere` on `users.location_geo`

> If the script fails, create them by hand: see
> [`workshop/INDEXES_MANUAL.md`](workshop/INDEXES_MANUAL.md).

Indexes take **1–3 minutes** to reach `READY`.

---

## Step 6 — Configure `.env`

```bash
cd fasion_v2
cp .env.example .env
```

Open `.env` and fill in:
- `MONGODB_URI` — your Atlas string (Step 1)
- `VOYAGE_API_KEY` — your Voyage key (Step 2)
- The LLM (Step 2):
  ```
  LLM_PROVIDER=cloudflare
  CLOUDFLARE_ACCOUNT_ID=<account-id>
  CLOUDFLARE_API_TOKEN=<token>
  ```
  The `AZURE_OPENAI_*` lines can stay as placeholders when you don't use Azure.

---

## Step 7 — Verify & run

```bash
# from the repo root
python workshop/verify_setup.py
```

It checks connectivity, collections, indexes, your Voyage key and a tiny chat
call to the LLM you picked in `LLM_PROVIDER`. When everything
is ✅:

```bash
cd fasion_v2
python app.py
```

Open **http://localhost:7861/** and try a search like
*"I need summer outfits for a beach vacation"* (User ID: `user_101`).

---

## Troubleshooting

| Symptom | Fix |
|--------|-----|
| `MONGODB_URI not set` | Fill `fasion_v2/.env` (Step 6). |
| Search returns nothing / `$vectorSearch` error | Indexes not READY. Re-run `create_indexes.py`, wait for READY, or build manually. |
| `numDimensions` / dimension mismatch | `vector_index` must be **1024** dims. Recreate it. |
| Auth / connection timeout | Check Atlas **Network Access** allows your IP (`0.0.0.0/0`) and the user/password in the URI. Local Docker: `docker start fashion-atlas-local`. |
| `missing: CLOUDFLARE_...` / `LLM_PROVIDER=...` in check 1 | Set `LLM_PROVIDER` to `cloudflare`, `deepseek` or `azure` and fill that provider's keys. |
| Check 7 (Chat LLM) fails with 401/403 | Cloudflare: wrong Account ID, or the token lacks the Workers AI permission / has an IP filter. DeepSeek/Azure: re-check the key (Azure: endpoint needs a trailing `/`). |
| Search works but keywords are empty | Cloudflare free daily allowance used up (resets daily) — the app falls back to vector-only search. |
| Voyage check fails | Re-check your Voyage key / free-tier quota. |
| `mongorestore: command not found` | Install MongoDB Database Tools (Step 0). |
| Over 512 MB on M0 | You imported too much. Use the provided bundle only (don't import the full catalog). |

---

## For the instructor (one-time data prep)

> Participants don't need this — it documents how the data bundle was produced.

1. Dump a slim `products` (~400 MB) plus full `users`/`orders` from the source DB
   (does **not** modify the source):

   ```bash
   # products: id <= 39783 (30k) + the 28 order-referenced items above that id
   mongodump --uri="<source-uri>" --db=fashion_db --collection=products \
     --query='{"$or":[{"id":{"$lte":39783}},{"id":{"$in":[39988,42256,42258,42265,42270,44584,44725,44921,46623,47392,49070,49486,49716,51379,51380,51499,51658,54543,54588,54924,56844,56850,56855,57138,58148,58183,58513,59263]}}]}' \
     --out=./demo_dump --gzip
   mongodump --uri="<source-uri>" --db=fashion_db --collection=users  --out=./demo_dump --gzip
   mongodump --uri="<source-uri>" --db=fashion_db --collection=orders --out=./demo_dump --gzip
   ```

2. Package & upload:

   ```bash
   tar -czf fashion_demo_data.tar.gz demo_dump/
   ```
   Publish it as a GitHub release asset and/or a Hugging Face dataset file
   (current: release `data-v1` and `zongyinzou/hackathon-2026-mongodb-meetup-data`),
   and update the URLs in Step 4.

3. Push code + workshop materials to `zzyn/hackathon-2026-aws-mongodb-meetup`
   (the real `.env` and `demo_dump/` are gitignored — never commit them).

4. Participants create their own free Cloudflare Workers AI token (Step 2), so
   no shared LLM keys are needed. If you do hand out shared DeepSeek/Azure keys,
   share them privately and rotate them after the workshop.
