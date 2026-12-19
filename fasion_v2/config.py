# config.py
"""
Configuration for Shopping Guide AI (Fashion v2).

Reads from environment variables (.env file or the host environment):
  - Chat LLM (search query understanding + preference extraction):
    Azure OpenAI, DeepSeek or Cloudflare Workers AI — see LLM_PROVIDER
  - MongoDB Atlas (fashion_db)
  - Voyage AI (text embeddings + reranker)

No Mem0 / Azure embeddings: long-term preferences are extracted by the chat LLM
and stored in users.preferences (pure MongoDB). This keeps the Atlas
Search/Vector index count within the M0 free-tier limit (3 search indexes).
"""
import os
from dotenv import load_dotenv

load_dotenv()

# --- Azure OpenAI (GPT-4o) — query understanding + preference extraction ---
AZURE_OPENAI_API_KEY = os.environ.get("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_ENDPOINT = os.environ.get("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_DEPLOYMENT = os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
AZURE_OPENAI_API_VERSION = os.environ.get("AZURE_OPENAI_API_VERSION", "2023-05-15")

# --- LLM provider switch: "azure" (default), "deepseek" or "cloudflare" ---
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "azure").lower()

# --- DeepSeek (OpenAI-compatible API) ---
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

# --- Cloudflare Workers AI (OpenAI-compatible API, free daily allowance) ---
# Avoid reasoning models (e.g. DeepSeek-R1 distills): their <think> output
# breaks the JSON parsing in search.py / memory.py.
CLOUDFLARE_ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
CLOUDFLARE_API_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "")
CLOUDFLARE_MODEL = os.environ.get("CLOUDFLARE_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast")

# --- MongoDB Atlas ---
MONGODB_URI = os.environ.get("MONGODB_URI", "")
DB_NAME = os.environ.get("DB_NAME", "fashion_db")

# --- Voyage AI (text embeddings + reranker) ---
VOYAGE_API_KEY = os.environ.get("VOYAGE_API_KEY", "")
VOYAGE_EMBED_MODEL = os.environ.get("VOYAGE_EMBED_MODEL", "voyage-3.5")
VOYAGE_RERANK_MODEL = os.environ.get("VOYAGE_RERANK_MODEL", "rerank-2")

# --- Atlas search index names (must exist on the products collection) ---
VECTOR_INDEX = os.environ.get("VECTOR_INDEX", "vector_index")
TEXT_INDEX = os.environ.get("TEXT_INDEX", "default")

# --- Server ---
PORT = int(os.environ.get("PORT", 7861))
