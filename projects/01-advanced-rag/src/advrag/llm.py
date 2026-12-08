"""One place for LLM calls: models, fallbacks, streaming, structured output and cost tracking.

Two providers share the same three functions (complete, stream, parse):
- anthropic:  Claude through the Anthropic SDK (default when ANTHROPIC_API_KEY is set)
- openrouter: free open models through OpenRouter's OpenAI-compatible API (when only OPENROUTER_API_KEY is set)
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from .config import MODEL_PRICES, OPENROUTER_MODELS, PROVIDER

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


# ---------------------------------------------------------------- OpenRouter (free open models)
OPENROUTER_URL = "https://openrouter.ai/api/v1"
_or_client = None


@dataclass
class _Usage:
    input_tokens: int = 0
    output_tokens: int = 0


def or_client():
    global _or_client
    if _or_client is None:
        from openai import OpenAI

        _or_client = OpenAI(
            api_key=os.environ["OPENROUTER_API_KEY"],
            base_url=OPENROUTER_URL,
            max_retries=6,  # free models are often rate-limited; the SDK backs off and retries 429s
            default_headers={"X-Title": "Corvane RAG portfolio"},
        )
    return _or_client


def _or_messages(prompt: str, system: str | None) -> list[dict]:
    msgs = [{"role": "system", "content": system}] if system else []
    return msgs + [{"role": "user", "content": prompt}]


def _or_extra(model: str) -> dict:
    """OpenRouter model fallbacks: if the first free model is rate-limited, try the next."""
    fallbacks = [m for m in OPENROUTER_MODELS if m != model]
    return {
        "models": [model, *fallbacks][:3],
        "reasoning": {"effort": os.getenv("OPENROUTER_REASONING", "low")},
    }


def _or_usage(resp) -> _Usage:
    u = getattr(resp, "usage", None)
    return _Usage(getattr(u, "prompt_tokens", 0) or 0, getattr(u, "completion_tokens", 0) or 0)


def _or_complete(prompt: str, model: str, system: str | None, max_tokens: int, response_format=None) -> str:
    t0 = time.perf_counter()
    kw = {"response_format": response_format} if response_format else {}
    resp = or_client().chat.completions.create(
        model=model,
        messages=_or_messages(prompt, system),
        max_tokens=max(max_tokens, 4000),  # reasoning models spend tokens before answering
        extra_body=_or_extra(model),
        **kw,
    )
    LEDGER.record(model, _or_usage(resp), time.perf_counter() - t0)
    if not resp.choices:
        raise RuntimeError(f"OpenRouter returned no choices: {resp}")
    return (resp.choices[0].message.content or "").strip()


def _or_stream(prompt: str, model: str, system: str | None, max_tokens: int) -> Iterator[str]:
    t0 = time.perf_counter()
    usage = _Usage()
    events = or_client().chat.completions.create(
        model=model,
        messages=_or_messages(prompt, system),
        max_tokens=max(max_tokens, 4000),
        stream=True,
        stream_options={"include_usage": True},
        extra_body=_or_extra(model),
    )
    for ev in events:
        if getattr(ev, "usage", None):
            usage = _or_usage(ev)
        if ev.choices and ev.choices[0].delta and ev.choices[0].delta.content:
            yield ev.choices[0].delta.content
    LEDGER.record(model, usage, time.perf_counter() - t0)


def _first_json_object(text: str) -> str:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    start = text.find("{")
    if start < 0:
        raise ValueError("no JSON object in response")
    depth = 0
    for i, ch in enumerate(text[start:], start):
        depth += ch == "{"
        depth -= ch == "}"
        if depth == 0:
            return text[start : i + 1]
    raise ValueError("unterminated JSON object")


def _or_parse(prompt: str, output_format: type[T], model: str, system: str | None, max_tokens: int) -> T:
    schema = output_format.model_json_schema()
    fmt = {"type": "json_schema", "json_schema": {"name": output_format.__name__, "schema": schema}}
    instruction = f"\n\nRespond with only a JSON object matching this JSON schema:\n{json.dumps(schema)}"
    last_error: Exception | None = None
    for _ in range(3):
        extra = (
            f"\n\nYour previous reply was invalid ({last_error}). Return valid JSON only."
            if last_error
            else ""
        )
        text = _or_complete(prompt + instruction + extra, model, system, max_tokens, response_format=fmt)
        try:
            return output_format.model_validate_json(_first_json_object(text))
        except ValueError as e:  # pydantic.ValidationError is a ValueError
            last_error = e
    raise RuntimeError(f"Model did not return valid {output_format.__name__}: {last_error}")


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
    if PROVIDER == "openrouter":
        return _or_complete(prompt, model, system, max_tokens)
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
    if PROVIDER == "openrouter":
        yield from _or_stream(prompt, model, system, max_tokens)
        return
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
    if PROVIDER == "openrouter":
        return _or_parse(prompt, output_format, model, system, max_tokens)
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
