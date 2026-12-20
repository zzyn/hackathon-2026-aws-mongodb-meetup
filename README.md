# Fashion AI Shopping Guide — MongoDB Meetup 2026

A hands-on demo for the 2026 MongoDB meetup: a **fashion shopping-guide agent**
that turns a plain-language request ("I need formal business attire for office
meetings") into product search results, lets you pick items, and places an order.

Everything retrieval-related runs inside **MongoDB Atlas**: vector search,
full-text search, the hybrid fusion of both, geo queries, and the agent's state.

## Stack

| Layer | Technology |
|-------|------------|
| Agent workflow | LangGraph (state checkpointed to MongoDB) |
| Database & search | MongoDB Atlas: Vector Search, Atlas Search, `$rankFusion`, `$geoNear` |
| Embeddings & rerank | Voyage AI `voyage-3.5` + `rerank-2` |
| Chat LLM | Cloudflare Workers AI, DeepSeek or Azure OpenAI (`LLM_PROVIDER`) |
| UI | Gradio |

## How a search works

```
user request
   │
   ├─ LLM ──► keywords, filters (article type, season, gender), "trending near me?"
   ├─ Voyage ──► query embedding
   ▼
MongoDB Atlas
   $rankFusion ( $vectorSearch  ×0.7  +  $search full-text ×0.3 )
   + $geoNear on users / $lookup on orders  (regional trends)
   ▼
Voyage rerank-2 ──► results ──► pick items ──► checkout (order saved to MongoDB)
                                                   └─► LLM distills preferences
                                                       into users.preferences
```

## What's in this repo

| Path | What it is |
|------|------------|
| [`fasion_v2/`](fasion_v2/) | The app. Its [README](fasion_v2/README.md) covers architecture, configuration, running locally and deploying to Hugging Face Spaces |
| [`workshop/create_indexes.py`](workshop/create_indexes.py) | Creates the Atlas Vector Search, Atlas Search and 2dsphere indexes |
| [`workshop/INDEXES_MANUAL.md`](workshop/INDEXES_MANUAL.md) | The same indexes, created by hand in the Atlas UI |
| [`workshop/verify_setup.py`](workshop/verify_setup.py) | Pre-flight health check |
| [`WORKSHOP_SETUP.md`](WORKSHOP_SETUP.md) | Step-by-step participant guide |

The demo data (`fashion_demo_data.tar.gz`, ~160 MB download, ~400 MB restored:
30,028 products with embeddings, plus users and orders) is not in git. Download it
from the [`data-v1` release](https://github.com/zzyn/hackathon-2026-aws-mongodb-meetup/releases/tag/data-v1)
or the [Hugging Face dataset](https://huggingface.co/datasets/zongyinzou/hackathon-2026-mongodb-meetup-data).
It fits the free Atlas **M0** tier.

## Quick start

```bash
git clone git@github.com:zzyn/hackathon-2026-aws-mongodb-meetup.git
cd hackathon-2026-aws-mongodb-meetup/fasion_v2

python3 -m venv venv
venv/bin/pip install -r requirements.txt
cp .env.example .env     # MONGODB_URI, VOYAGE_API_KEY, LLM_PROVIDER + its keys

# load the demo data and build the indexes (once)
curl -L https://github.com/zzyn/hackathon-2026-aws-mongodb-meetup/releases/download/data-v1/fashion_demo_data.tar.gz | tar -xz -C ..
mongorestore --uri="$MONGODB_URI" --gzip --nsInclude="fashion_db.*" ../demo_dump
venv/bin/python ../workshop/create_indexes.py

venv/bin/python app.py   # → http://localhost:7861/
```

No Atlas cluster? Run `mongodb/mongodb-atlas-local` in Docker instead; see
[Data / MongoDB](fasion_v2/README.md#data--mongodb) in the app README.

## Try it

1. Enter a user ID, e.g. `user_101`.
2. Ask for something: *"I need formal business attire for office meetings"*.
3. Click **① Search Products**, tick a few items, then **② Place Order**.
4. Ask *"What are people near me buying?"* to see regional trends via `$geoNear`.
