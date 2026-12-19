# clients.py
"""
Singleton clients for the Shopping Guide AI (Fashion v2).

Initializes (once at import time):
  - MongoDB Atlas client + database handle
  - Voyage AI client (embeddings + reranker)
  - Chat model (LangChain wrapper): Azure OpenAI, DeepSeek or Cloudflare Workers AI

No Mem0: long-term preferences are extracted by the LLM and stored directly in
the `users.preferences` array (pure MongoDB). This keeps the Atlas Search/Vector
index count low enough for the M0 free tier (max 3 search indexes).
"""
import certifi
from pymongo import MongoClient

import voyageai
from langchain_openai import AzureChatOpenAI, ChatOpenAI

from config import (
    MONGODB_URI, DB_NAME, VOYAGE_API_KEY,
    AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_VERSION,
    AZURE_OPENAI_DEPLOYMENT,
    LLM_PROVIDER, DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL,
    CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN, CLOUDFLARE_MODEL,
)

print("Initializing clients (v2)...")

# --- MongoDB ---
# Atlas (mongodb+srv) needs TLS; a local container (mongodb://localhost) does not.
if MONGODB_URI.startswith("mongodb+srv://"):
    mongodb_client = MongoClient(MONGODB_URI, tls=True, tlsCAFile=certifi.where())
else:
    mongodb_client = MongoClient(MONGODB_URI)
db = mongodb_client[DB_NAME]

# --- Voyage AI ---
voyageai_client = voyageai.Client(api_key=VOYAGE_API_KEY)

# --- Chat model (query understanding + preference extraction) ---
if LLM_PROVIDER == "deepseek":
    llm = ChatOpenAI(
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        model=DEEPSEEK_MODEL,
        temperature=0.7,
        max_tokens=2000,
    )
elif LLM_PROVIDER == "cloudflare":
    llm = ChatOpenAI(
        api_key=CLOUDFLARE_API_TOKEN,
        base_url=f"https://api.cloudflare.com/client/v4/accounts/{CLOUDFLARE_ACCOUNT_ID}/ai/v1",
        model=CLOUDFLARE_MODEL,
        temperature=0.7,
        max_tokens=2000,
    )
else:
    llm = AzureChatOpenAI(
        api_key=AZURE_OPENAI_API_KEY,
        azure_endpoint=AZURE_OPENAI_ENDPOINT,
        api_version=AZURE_OPENAI_API_VERSION,
        azure_deployment=AZURE_OPENAI_DEPLOYMENT,
        temperature=0.7,
        max_tokens=2000,
    )
print(f"🤖 LLM provider: {LLM_PROVIDER}")

print("✅ All clients initialized (v2)")
