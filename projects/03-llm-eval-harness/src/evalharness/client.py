"""Small client for free models with structured output. It refuses paid models, so a run can't cost money."""

from __future__ import annotations

import json
import os
import re
import threading
import time
from pathlib import Path
from typing import TypeVar

from dotenv import load_dotenv
from pydantic import BaseModel

REPO_ROOT = Path(__file__).resolve().parents[4]
load_dotenv(REPO_ROOT / ".env")

T = TypeVar("T", bound=BaseModel)
PROVIDERS = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "cloudflare": (
        "https://api.cloudflare.com/client/v4/accounts/{CLOUDFLARE_ACCOUNT_ID}/ai/v1",
        "CLOUDFLARE_API_TOKEN",
    ),
    "ollama": ("http://127.0.0.1:11434/v1", None),  # runs on this computer, no key and no limits
}
# Seconds between requests. OpenRouter allows about 20 free requests a minute across all free models.
PACE = {"groq": 0.0, "openrouter": 3.3, "cloudflare": 0.5, "ollama": 0.0}
_clients: dict = {}
_next_slot: dict[str, float] = {}
_pace_lock = threading.Lock()


def wait_turn(provider: str) -> None:
    with _pace_lock:
        now = time.monotonic()
        slot = max(now, _next_slot.get(provider, 0.0))
        _next_slot[provider] = slot + PACE[provider]
    time.sleep(slot - now)


def split_model(model: str) -> tuple[str, str]:
    provider, _, name = model.partition(":")
    if provider not in PROVIDERS or not name:
        raise ValueError(
            f"Model must look like groq:<id>, cloudflare:<id>, ollama:<id> or openrouter:<id>:free, got {model!r}"
        )
    if provider == "openrouter" and not name.endswith(":free"):
        raise ValueError(f"Only free OpenRouter models are allowed here, got {model!r}")
    return provider, name


def _client(provider: str):
    if provider not in _clients:
        from openai import OpenAI

        url, key = PROVIDERS[provider]
        if provider == "cloudflare":
            url = url.format(CLOUDFLARE_ACCOUNT_ID=os.environ["CLOUDFLARE_ACCOUNT_ID"])
        _clients[provider] = OpenAI(
            api_key=os.environ[key] if key else "local", base_url=url, max_retries=4, timeout=120
        )
    return _clients[provider]


def first_json_object(text: str) -> str:
    """The first balanced {...} in the text, ignoring braces inside strings."""
    start = text.find("{")
    if start < 0:
        raise ValueError("no JSON object in reply")
    try:
        _, end = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError as e:
        raise ValueError(f"invalid JSON: {e}") from e
    return text[start : start + end]


def ask(prompt: str, schema: type[T], model: str, temperature: float | None = 0) -> tuple[T, dict]:
    """Ask for JSON matching `schema`. Returns the parsed reply and usage. Retries invalid JSON twice.

    `temperature=None` uses the provider's default, which is how projects 01 and 02 called the judge.
    """
    provider, name = split_model(model)
    spec = json.dumps(schema.model_json_schema())
    prompt = f"{prompt}\n\nRespond with only a JSON object matching this JSON schema:\n{spec}"
    kwargs: dict = {"max_tokens": 1500, "response_format": {"type": "json_object"}}
    if provider == "openrouter":
        kwargs = {"max_tokens": 6000, "extra_body": {"reasoning": {"effort": "low"}}}
    elif provider == "cloudflare":
        kwargs["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}  # as on Groq
    elif "qwen3" in name:
        kwargs["reasoning_effort"] = "none"  # same setting as projects 01 and 02
    if temperature is not None:
        kwargs["temperature"] = temperature
    error = None
    for attempt in range(3):
        extra = f"\n\nYour last reply was invalid ({error}). Return valid JSON only." if error else ""
        wait_turn(provider)
        t0 = time.perf_counter()
        resp = _client(provider).chat.completions.create(
            model=name, messages=[{"role": "user", "content": prompt + extra}], **kwargs
        )
        text = (resp.choices[0].message.content if resp.choices else "") or ""
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
        try:
            parsed = schema.model_validate_json(first_json_object(text))
        except ValueError as e:
            error = str(e)[:300]
            continue
        usage = {
            "input_tokens": getattr(resp.usage, "prompt_tokens", 0) or 0,
            "output_tokens": getattr(resp.usage, "completion_tokens", 0) or 0,
            "attempts": attempt + 1,
            "seconds": round(time.perf_counter() - t0, 2),
        }
        return parsed, usage
    raise RuntimeError(f"{model} did not return valid {schema.__name__}: {error}")
