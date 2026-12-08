"""Vercel entrypoint: both Corvane apps in one serverless function.

    /         Docs Assistant (project 01)
    /agent/   Agentic Assistant (project 02)

`prepare.py` copies this file into build/ next to the two packages, the corpus, the database, the
precomputed vectors and the ONNX models. Vercel runs the FastAPI `app` defined here.
"""

from __future__ import annotations

import os
import shutil
import sys
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "projects/01-advanced-rag/src"), str(ROOT / "projects/02-agentic-rag/src")]

# Serverless settings: ONNX models, precomputed vectors, writable model cache in /tmp.
os.environ.setdefault("MODEL_RUNTIME", "onnx")
os.environ.setdefault("VECTOR_STORE", "numpy")
os.environ.setdefault("INDEX_DIR", str(ROOT / "index"))
_TMP_MODELS = Path("/tmp/corvane-models")
if (ROOT / "models").exists() and not _TMP_MODELS.exists():
    shutil.copytree(ROOT / "models", _TMP_MODELS)  # the bundle is read-only; the model loader writes locks
os.environ.setdefault("MODEL_CACHE_DIR", str(_TMP_MODELS))
# Free tiers have daily caps per model: when one is used up, answer with the next one that has a key.
os.environ.setdefault(
    "FALLBACK_MODELS",
    "groq:openai/gpt-oss-120b,groq:openai/gpt-oss-20b,groq:qwen/qwen3.8-27b,"
    "gemini:gemini-2.5-flash,openrouter:nvidia/nemotron-3.5-super-vl:free",
)

from advrag.api import app  # noqa: E402
from agentic_rag.api import app as agent_app  # noqa: E402
from fastapi import Request  # noqa: E402
from fastapi.responses import JSONResponse, RedirectResponse  # noqa: E402

# A public demo runs on free-tier API keys: cap questions per visitor so one person can't use up the quota.
LIMIT = int(os.getenv("ASKS_PER_HOUR", "20"))
_asks: dict[str, deque] = defaultdict(deque)
_lock = threading.Lock()


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.method == "POST" and request.url.path.endswith("/api/ask"):
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?")
        ip = ip.split(",")[0].strip()
        now = time.time()
        with _lock:
            q = _asks[ip]
            while q and now - q[0] > 3600:
                q.popleft()
            if len(q) >= LIMIT:
                return JSONResponse(
                    {"detail": f"Demo limit reached ({LIMIT} questions per hour). Please try again later."},
                    status_code=429,
                )
            q.append(now)
    return await call_next(request)


@app.api_route("/agent", methods=["GET", "HEAD"], include_in_schema=False)
def agent_redirect() -> RedirectResponse:
    return RedirectResponse("/agent/")  # relative API paths in the UI need the trailing slash


app.mount("/agent", agent_app)
