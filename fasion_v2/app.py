# app.py
"""
Shopping Guide AI (Fashion v2) — entry point.

A fashion shopping-guide built on LangGraph + MongoDB Atlas + Voyage AI + Azure OpenAI.
Workflow: Search Products -> select products -> Place Order.
Preferences are learned by the LLM and stored in users.preferences (no Mem0).

Removed vs the original Fashion AI:
  - Outfit generation + AI outfit images (no Gemini / no OpenAI image calls)
  - Virtual try-on

Run:
    python app.py
Then open http://localhost:7861/
"""
import os

import gradio as gr

from config import PORT
from ui import create_gradio_app

# On a ZeroGPU Hugging Face Space, startup fails unless at least one
# @spaces.GPU function exists. The app needs no GPU, so register a no-op.
try:
    import spaces

    @spaces.GPU
    def _zerogpu_placeholder():
        return None
except ImportError:
    pass


if os.environ.get("SPACE_ID"):
    # Hugging Face Spaces (Gradio SDK): HF runs app.py and expects Gradio
    # itself to listen on GRADIO_SERVER_NAME / GRADIO_SERVER_PORT (7860).
    demo = create_gradio_app()
    demo.launch()

elif __name__ == "__main__":
    print("=" * 40)
    print("SHOPPING GUIDE AI — v2 (LangGraph + MongoDB + Voyage + Azure OpenAI)")
    print("=" * 40)
    print("\n🚀 Starting server...\n")

    demo = create_gradio_app()

    import fastapi
    import uvicorn

    app_fastapi = fastapi.FastAPI()
    app_fastapi = gr.mount_gradio_app(app_fastapi, demo, path="/")

    print(f"🏠 Main app: http://localhost:{PORT}/")
    uvicorn.run(app_fastapi, host="0.0.0.0", port=int(os.environ.get("PORT", PORT)))
