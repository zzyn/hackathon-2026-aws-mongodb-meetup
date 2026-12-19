#!/usr/bin/env python3
"""
verify_setup.py — One-shot health check before running the app.

Checks, in order:
  1. .env is filled (MONGODB_URI, VOYAGE_API_KEY + the keys for LLM_PROVIDER)
  2. MongoDB is reachable (Atlas, or a local mongodb-atlas-local container)
  3. products / users / orders collections have data
  4. vector_index + default search indexes exist and are READY
  5. users.location_geo 2dsphere index exists
  6. Voyage API key works (tiny embed call)
  7. Chat LLM works (tiny chat call to the LLM_PROVIDER the app uses)

Usage:
    python workshop/verify_setup.py
"""
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_app_dir = os.path.join(_here, "..", "fasion_v2")
_env_path = os.path.join(_app_dir, ".env")

# Keys each LLM_PROVIDER needs (mirrors fasion_v2/config.py).
LLM_REQUIRED = {
    "cloudflare": ["CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"],
    "deepseek": ["DEEPSEEK_API_KEY"],
    "azure": ["AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT"],
}

OK = "✅"
BAD = "❌"
WARN = "⚠️"

results = []


def check(label, fn):
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, f"error: {e}"
    icon = OK if ok else BAD
    print(f"{icon} {label}: {detail}")
    results.append(ok)
    return ok


def main():
    try:
        import certifi
        from pymongo import MongoClient
        from dotenv import load_dotenv
    except ImportError as e:
        sys.exit(f"{BAD} Missing dependency: {e}. Run: pip install -r fasion_v2/requirements.txt")

    load_dotenv(_env_path)
    uri = os.environ.get("MONGODB_URI", "")
    db_name = os.environ.get("DB_NAME", "fashion_db")
    voyage_key = os.environ.get("VOYAGE_API_KEY", "")
    provider = os.environ.get("LLM_PROVIDER", "azure").lower()

    print("=" * 56)
    print("Fashion AI Workshop — setup verification")
    print("=" * 56)

    # 1. env present
    def _env():
        if provider not in LLM_REQUIRED:
            return False, f"LLM_PROVIDER={provider!r} — use one of: {', '.join(LLM_REQUIRED)}"
        needed = ["MONGODB_URI", "VOYAGE_API_KEY"] + LLM_REQUIRED[provider]
        missing = [k for k in needed if not os.environ.get(k)]
        return (not missing), (f"all set (LLM_PROVIDER={provider})" if not missing
                               else f"missing: {', '.join(missing)}")
    if not check("1. .env variables", _env):
        print("\nFix .env first (copy fasion_v2/.env.example), then re-run.")
        return _summary()

    # 2. Atlas reachable
    client = None
    def _connect():
        nonlocal client
        if uri.startswith("mongodb+srv://"):  # Atlas: TLS
            client = MongoClient(uri, tls=True, tlsCAFile=certifi.where(), serverSelectionTimeoutMS=8000)
        else:  # local container: no TLS
            client = MongoClient(uri, serverSelectionTimeoutMS=8000)
        client.admin.command("ping")
        return True, "connected"
    if not check("2. MongoDB connection", _connect):
        return _summary()

    db = client[db_name]

    # 3. collections
    counts = {}
    def _collections():
        for c in ["products", "users", "orders"]:
            counts[c] = db[c].estimated_document_count()
        ok = counts["products"] > 0 and counts["users"] > 0
        return ok, f"products={counts['products']}, users={counts['users']}, orders={counts['orders']}"
    check("3. Collections have data", _collections)

    # 4. search indexes READY
    def _search_indexes():
        idx = {ix["name"]: ix.get("status", "?") for ix in db["products"].list_search_indexes()}
        need = ["vector_index", "default"]
        statuses = {n: idx.get(n, "MISSING") for n in need}
        ok = all(s == "READY" for s in statuses.values())
        return ok, " | ".join(f"{n}={s}" for n, s in statuses.items())
    check("4. products search indexes READY", _search_indexes)

    # 5. 2dsphere
    def _geo():
        info = db["users"].index_information()
        has = any("2dsphere" in str(v.get("key", "")) for v in info.values())
        return has, ("present" if has else "MISSING (regional trending disabled)")
    check("5. users 2dsphere index", _geo)

    # 6. Voyage
    def _voyage():
        import voyageai
        c = voyageai.Client(api_key=voyage_key)
        r = c.embed(["hello"], model=os.environ.get("VOYAGE_EMBED_MODEL", "voyage-3.5"), input_type="document")
        dim = len(r.embeddings[0])
        return dim == 1024, f"embedding works, dim={dim}"
    check("6. Voyage API key", _voyage)

    # 7. Chat LLM — use the app's own client so this tests exactly what the app runs
    def _llm():
        sys.path.insert(0, _app_dir)
        from clients import llm
        out = llm.invoke("Reply with the single word: ok").content
        model = getattr(llm, "model_name", None) or getattr(llm, "deployment_name", "")
        return bool(out and out.strip()), f"{provider} ({model}) replied: {out.strip()[:30]!r}"
    check(f"7. Chat LLM ({provider})", _llm)

    _summary()


def _summary():
    print("=" * 56)
    if all(results):
        print(f"{OK} All checks passed — run:  cd fasion_v2 && python app.py")
    else:
        print(f"{BAD} Some checks failed. See WORKSHOP_SETUP.md → Troubleshooting.")
    print("=" * 56)


if __name__ == "__main__":
    main()
