"""FastAPI service for the agent. Streams each graph step as it finishes (Server-Sent Events)."""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Literal

from advrag import llm
from advrag.config import has_llm_credentials
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from .graph import GRAPH, current_sources

app = FastAPI(title="Corvane Agentic Assistant", version="0.1.0")
STATIC = Path(__file__).resolve().parents[2] / "static"


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    audience: Literal["public", "internal"] = "public"


def sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


@app.api_route("/", methods=["GET", "HEAD"])  # link-preview crawlers (LinkedIn) send HEAD first
def home() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.api_route("/og.png", methods=["GET", "HEAD"], include_in_schema=False)
def og_image() -> FileResponse:
    return FileResponse(STATIC / "og.png", media_type="image/png")


@app.get("/api/graph")
def graph() -> dict:
    return {"mermaid": GRAPH.get_graph().draw_mermaid()}


@app.post("/api/ask")
def ask(req: AskRequest) -> StreamingResponse:
    if not has_llm_credentials():
        raise HTTPException(503, "No LLM key configured: add an API key to .env (see .env.example).")

    def events() -> Iterator[str]:
        t0, cost0 = time.perf_counter(), llm.LEDGER.cost()
        state: dict = {"question": req.question, "audience": req.audience, "sources": [], "trace": []}
        try:
            for update in GRAPH.stream(state, {"recursion_limit": 25}, stream_mode="updates"):
                for delta in update.values():
                    for t in (delta or {}).get("trace", []):
                        yield sse("step", t)
                    for key, val in (delta or {}).items():
                        if key in ("sources", "trace"):
                            state[key] = state.get(key, []) + val
                        else:
                            state[key] = val
        except llm.RefusalError:
            state["answer"] = "I can't help with that request."
        except Exception as e:  # noqa: BLE001 - show the visitor a message instead of a dead stream
            state["answer"] = f"_{llm.friendly_error(e)}_"
        srcs = [
            {k: s[k] for k in ("kind", "title", "path", "audience", "text")} for s in current_sources(state)
        ]
        yield sse("answer", {"answer": state.get("answer", ""), "sources": srcs, "route": state.get("route")})
        yield sse(
            "done",
            {"seconds": round(time.perf_counter() - t0, 2), "usd": round(llm.LEDGER.cost() - cost0, 5)},
        )

    return StreamingResponse(events(), media_type="text/event-stream")
