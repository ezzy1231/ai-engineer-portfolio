"""Thin wrapper around the Anthropic SDK: one place for models, fallbacks, streaming and cost tracking."""

from __future__ import annotations

import threading
import time
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from .config import MODEL_PRICES

T = TypeVar("T", bound=BaseModel)

# Server-side refusal fallback (beta). Supported on Opus 5.5 and Sonnet 5.5; Haiku has none.
FALLBACK_BETA = "server-side-fallback-2026-07-01"
FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5"}


@dataclass
class CallStats:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    seconds: float = 0.0


@dataclass
class Ledger:
    """Thread-safe token and cost accounting, per model."""

    by_model: dict[str, CallStats] = field(default_factory=lambda: defaultdict(CallStats))
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def record(self, model: str, usage, seconds: float) -> None:
        with self._lock:
            s = self.by_model[model]
            s.calls += 1
            s.input_tokens += getattr(usage, "input_tokens", 0) or 0
            s.output_tokens += getattr(usage, "output_tokens", 0) or 0
            s.cache_read_tokens += getattr(usage, "cache_read_input_tokens", 0) or 0
            s.seconds += seconds

    def cost(self, model: str | None = None) -> float:
        total = 0.0
        for m, s in self.by_model.items():
            if model and m != model:
                continue
            pin, pout = MODEL_PRICES.get(m, (0.0, 0.0))
            # cache reads bill at ~10% of the input price
            total += (s.input_tokens * pin + s.cache_read_tokens * pin * 0.1 + s.output_tokens * pout) / 1e6
        return total

    def snapshot(self) -> dict:
        return {m: vars(s).copy() | {"usd": round(self.cost(m), 5)} for m, s in self.by_model.items()}


LEDGER = Ledger()
_client: anthropic.Anthropic | None = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(max_retries=4)
    return _client


class RefusalError(RuntimeError):
    pass


def _request_kwargs(model: str, effort: str | None) -> dict:
    kw: dict = {}
    if effort:
        kw["output_config"] = {"effort": effort}
    if model in FALLBACK_MODELS:
        kw["betas"] = [FALLBACK_BETA]
        kw["fallbacks"] = "default"
    return kw


def _text(message) -> str:
    if message.stop_reason == "refusal":
        raise RefusalError(f"Model declined: {getattr(message.stop_details, 'category', None)}")
    return "".join(b.text for b in message.content if b.type == "text").strip()


def complete(
    prompt: str,
    *,
    model: str,
    system: str | None = None,
    max_tokens: int = 2048,
    effort: str | None = "low",
) -> str:
    """Single non-streaming call that returns the text answer."""
    kw = _request_kwargs(model, effort)
    if system:
        kw["system"] = system
    t0 = time.perf_counter()
    msg = client().beta.messages.create(
        model=model, max_tokens=max_tokens, messages=[{"role": "user", "content": prompt}], **kw
    )
    LEDGER.record(model, msg.usage, time.perf_counter() - t0)
    return _text(msg)


def stream(
    prompt: str,
    *,
    model: str,
    system: str | None = None,
    max_tokens: int = 8000,
    effort: str | None = "low",
) -> Iterator[str]:
    """Yield text deltas as they arrive; records usage when the stream ends."""
    kw = _request_kwargs(model, effort)
    if system:
        kw["system"] = system
    t0 = time.perf_counter()
    with client().beta.messages.stream(
        model=model, max_tokens=max_tokens, messages=[{"role": "user", "content": prompt}], **kw
    ) as s:
        yield from s.text_stream
        final = s.get_final_message()
    LEDGER.record(model, final.usage, time.perf_counter() - t0)
    if final.stop_reason == "refusal":
        raise RefusalError("Model declined to answer")


def parse(
    prompt: str,
    output_format: type[T],
    *,
    model: str,
    system: str | None = None,
    max_tokens: int = 2048,
    effort: str | None = "low",
) -> T:
    """Structured output validated against a Pydantic model."""
    kw: dict = {"output_config": {"effort": effort}} if effort else {}
    if system:
        kw["system"] = system
    t0 = time.perf_counter()
    msg = client().messages.parse(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
        output_format=output_format,
        **kw,
    )
    LEDGER.record(model, msg.usage, time.perf_counter() - t0)
    if msg.stop_reason == "refusal":
        raise RefusalError("Model declined")
    return msg.parsed_output
