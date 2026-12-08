"""FastAPI service: streaming answers (Server-Sent Events), search, and a source viewer for citations."""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from . import llm
from .config import PROJECT_DIR, SETTINGS, has_llm_credentials
from .generate import answer_stream
from .retriever import RetrievalConfig, corpus, get_index, retrieve

app = FastAPI(title="Corvane Docs Assistant", version="0.1.0")
STATIC = PROJECT_DIR / "static"


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    audience: Literal["public", "internal"] = "public"


def sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@app.on_event("startup")
def warm_up() -> None:
    get_index(RetrievalConfig())  # build/load the index before the first request


@app.api_route("/", methods=["GET", "HEAD"])  # link-preview crawlers (LinkedIn) send HEAD first
def home() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.api_route("/og.png", methods=["GET", "HEAD"], include_in_schema=False)
def og_image() -> FileResponse:
    return FileResponse(STATIC / "og.png", media_type="image/png")


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "llm_configured": has_llm_credentials(), "answer_model": SETTINGS.answer_model}


@app.get("/api/search")
def search(q: str, audience: Literal["public", "internal"] = "public", k: int = 5) -> list[dict]:
    hits = retrieve(q, RetrievalConfig(top_k=k), audience)
    return [
        {
            "doc_id": h.chunk.doc_id,
            "title": h.chunk.title,
            "section": h.chunk.section,
            "path": h.chunk.path,
            "relevance": h.relevance,
            "text": h.chunk.context_text,
        }
        for h in hits
    ]


@app.post("/api/ask")
def ask(req: AskRequest) -> StreamingResponse:
    if not has_llm_credentials():
        raise HTTPException(503, "No LLM key configured: add an API key to .env (see .env.example).")

    def events() -> Iterator[str]:
        t0 = time.perf_counter()
        cost0 = llm.LEDGER.cost()
        try:
            sources, chunks = answer_stream(req.question, audience=req.audience)
            yield sse("sources", [vars(s) for s in sources])
            for text in chunks:
                yield sse("delta", text)
        except llm.RefusalError:
            yield sse("delta", "I can't help with that request.")
        except Exception as e:  # noqa: BLE001 - show the visitor a message instead of a dead stream
            yield sse("delta", f"\n\n_{llm.friendly_error(e)}_")
        yield sse(
            "done",
            {"seconds": round(time.perf_counter() - t0, 2), "usd": round(llm.LEDGER.cost() - cost0, 5)},
        )

    return StreamingResponse(events(), media_type="text/event-stream")


@app.get("/api/docs/{doc_id}")
def get_doc(doc_id: str, audience: Literal["public", "internal"] = "public") -> dict:
    for d in corpus():
        if d.id == doc_id and (audience == "internal" or d.audience == "public"):
            return {
                "id": d.id,
                "title": d.title,
                "path": d.path,
                "updated": d.last_updated,
                "markdown": d.text,
            }
    raise HTTPException(404, "Document not found")
