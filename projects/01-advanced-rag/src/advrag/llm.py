"""One place for LLM calls: models, fallbacks, streaming, structured output and cost tracking.

Every model id names its provider, and the same three functions (complete, stream, parse) serve all of them:
- anthropic:   Claude through the Anthropic SDK (`claude-opus-5-5`)
- groq:        free open models through Groq's OpenAI-compatible API (`groq:openai/gpt-oss-120b`)
- gemini:      Gemini through Google's OpenAI-compatible API (`gemini:gemini-3.5-flash`)
- openrouter:  free open models through OpenRouter (`openrouter:nvidia/nemotron-3.5-super-vl:free`)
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

from .config import MODEL_PRICES, OPENROUTER_MODELS, provider_of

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


# ---------------------------------------------------------------- OpenAI-compatible providers (free tiers)
OPENAI_COMPATIBLE = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
}
_oa_clients: dict = {}
_oa_lock = threading.Lock()


@dataclass
class _Usage:
    input_tokens: int = 0
    output_tokens: int = 0


def oa_client(provider: str):
    with _oa_lock:
        if provider not in _oa_clients:
            from openai import OpenAI

            url, key = OPENAI_COMPATIBLE[provider]
            _oa_clients[provider] = OpenAI(
                api_key=os.environ[key],
                base_url=url,
                # Free tiers rate-limit per minute; the SDK honors retry-after and backs off. With fallback
                # models configured, fail over quickly instead (daily limits don't clear with retries).
                max_retries=2 if os.getenv("FALLBACK_MODELS") else 8,
                default_headers={"X-Title": "Corvane RAG portfolio"} if provider == "openrouter" else None,
            )
        return _oa_clients[provider]


def _model_id(model: str) -> str:
    """Strip the provider prefix: `groq:openai/gpt-oss-120b` -> `openai/gpt-oss-120b`."""
    p = provider_of(model)
    return model.split(":", 1)[1] if model.startswith(f"{p}:") else model


# gpt-oss sometimes cites in its native format (【4†L1-L4】) instead of the [4] the prompt asks for.
_NATIVE_CITE = re.compile(r"【(\d+)(?:†[^】]*)?】")


def _fix_citations(text: str) -> str:
    return _NATIVE_CITE.sub(r"[\1]", text)


def _oa_messages(prompt: str, system: str | None) -> list[dict]:
    msgs = [{"role": "system", "content": system}] if system else []
    return msgs + [{"role": "user", "content": prompt}]


def _oa_kwargs(provider: str, model_id: str, max_tokens: int) -> dict:
    """Per-provider request options: reasoning effort, token budget, fallbacks."""
    effort = os.getenv("REASONING_EFFORT", "low")
    if provider == "openrouter":
        # If the first free model is rate-limited, OpenRouter tries the next one.
        fallbacks = [m for m in OPENROUTER_MODELS if m != model_id]
        return {
            "max_tokens": max(max_tokens, 4000),  # reasoning models spend tokens before answering
            "extra_body": {"models": [model_id, *fallbacks][:3], "reasoning": {"effort": effort}},
        }
    if provider == "groq":
        kw: dict = {"max_tokens": min(max(max_tokens, 1500), 3000)}  # free tier: 8K tokens/minute per model
        if "gpt-oss" in model_id:
            kw["reasoning_effort"] = effort
        elif "qwen3" in model_id:
            kw["reasoning_effort"] = "none"
        return kw
    return {"max_tokens": max(max_tokens, 4000), "reasoning_effort": effort}  # gemini


def _oa_usage(resp) -> _Usage:
    u = getattr(resp, "usage", None)
    return _Usage(getattr(u, "prompt_tokens", 0) or 0, getattr(u, "completion_tokens", 0) or 0)


def _oa_complete(prompt: str, model: str, system: str | None, max_tokens: int, response_format=None) -> str:
    provider, model_id = provider_of(model), _model_id(model)
    kw = _oa_kwargs(provider, model_id, max_tokens)
    if response_format:
        kw["response_format"] = response_format
    t0 = time.perf_counter()
    resp = oa_client(provider).chat.completions.create(
        model=model_id, messages=_oa_messages(prompt, system), **kw
    )
    LEDGER.record(model, _oa_usage(resp), time.perf_counter() - t0)
    if not resp.choices:
        raise RuntimeError(f"{provider} returned no choices: {resp}")
    return _fix_citations(resp.choices[0].message.content or "").strip()


def _oa_stream(prompt: str, model: str, system: str | None, max_tokens: int) -> Iterator[str]:
    provider, model_id = provider_of(model), _model_id(model)
    t0 = time.perf_counter()
    usage = _Usage()
    events = oa_client(provider).chat.completions.create(
        model=model_id,
        messages=_oa_messages(prompt, system),
        stream=True,
        stream_options={"include_usage": True},
        **_oa_kwargs(provider, model_id, max_tokens),
    )
    pending = ""  # hold back text while a native citation (【...】) is still open
    for ev in events:
        if getattr(ev, "usage", None):
            usage = _oa_usage(ev)
        if ev.choices and ev.choices[0].delta and ev.choices[0].delta.content:
            pending += ev.choices[0].delta.content
            cut = pending.rfind("【")
            if cut == -1 or "】" in pending[cut:]:
                yield _fix_citations(pending)
                pending = ""
            elif cut > 0:
                yield _fix_citations(pending[:cut])
                pending = pending[cut:]
    if pending:
        yield _fix_citations(pending)
    LEDGER.record(model, usage, time.perf_counter() - t0)


# ---------------------------------------------------------------- fallbacks (public demo)
def _fallback_chain(model: str) -> list[str]:
    """`model`, then FALLBACK_MODELS (comma-separated) that have a key. Off unless FALLBACK_MODELS is set,
    so evaluations always measure the one model they report."""
    extra = [m.strip() for m in os.getenv("FALLBACK_MODELS", "").split(",") if m.strip()]
    chain = [model, *(m for m in extra if m != model)]
    return [
        m for m in chain if provider_of(m) == "anthropic" or os.getenv(OPENAI_COMPATIBLE[provider_of(m)][1])
    ]


def _retryable(e: Exception) -> bool:
    from openai import APIConnectionError, InternalServerError, RateLimitError

    return isinstance(e, RateLimitError | InternalServerError | APIConnectionError)


def _oa_with_fallbacks(fn, model: str, *args, **kwargs):
    last: Exception | None = None
    for m in _fallback_chain(model):
        try:
            return fn(m, *args, **kwargs)
        except Exception as e:
            if not _retryable(e):
                raise
            last = e
    raise last  # type: ignore[misc]


def _oa_stream_with_fallbacks(prompt: str, model: str, system: str | None, max_tokens: int) -> Iterator[str]:
    last: Exception | None = None
    for m in _fallback_chain(model):
        gen = _oa_stream(prompt, m, system, max_tokens)
        try:
            first = next(gen)  # the request (and any rate-limit error) happens here
        except StopIteration:
            return
        except Exception as e:
            if not _retryable(e):
                raise
            last = e
            continue
        yield first
        yield from gen
        return
    raise last  # type: ignore[misc]


def friendly_error(e: Exception) -> str:
    from openai import RateLimitError

    if isinstance(e, RateLimitError | anthropic.RateLimitError):
        return (
            "The free AI models behind this demo have hit their usage limit for now. "
            "Please try again in a few minutes."
        )
    return "Something went wrong while generating the answer. Please try again."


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


def _oa_parse(prompt: str, output_format: type[T], model: str, system: str | None, max_tokens: int) -> T:
    schema = output_format.model_json_schema()
    if provider_of(model) == "openrouter":
        fmt = {"type": "json_schema", "json_schema": {"name": output_format.__name__, "schema": schema}}
    else:  # JSON mode is supported more widely than full schemas; Pydantic validates the result
        fmt = {"type": "json_object"}
    instruction = f"\n\nRespond with only a JSON object matching this JSON schema:\n{json.dumps(schema)}"
    last_error: Exception | None = None
    for _ in range(3):
        extra = (
            f"\n\nYour previous reply was invalid ({last_error}). Return valid JSON only."
            if last_error
            else ""
        )
        text = _oa_complete(prompt + instruction + extra, model, system, max_tokens, response_format=fmt)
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
    if provider_of(model) != "anthropic":
        return _oa_with_fallbacks(lambda m: _oa_complete(prompt, m, system, max_tokens), model)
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
    if provider_of(model) != "anthropic":
        yield from _oa_stream_with_fallbacks(prompt, model, system, max_tokens)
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
    if provider_of(model) != "anthropic":
        return _oa_with_fallbacks(lambda m: _oa_parse(prompt, output_format, m, system, max_tokens), model)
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
