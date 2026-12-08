"""Central settings. Everything can be overridden with environment variables (or a .env file)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = PROJECT_DIR.parents[1]

load_dotenv(REPO_ROOT / ".env")
load_dotenv(PROJECT_DIR / ".env")

# Claude models (USD per 1M tokens: input, output) used for cost reporting.
MODEL_PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


def _default_provider() -> str:
    if os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"):
        return "anthropic"
    if os.getenv("GROQ_API_KEY"):
        return "groq"
    return "openrouter" if os.getenv("OPENROUTER_API_KEY") else "anthropic"


# LLM_PROVIDER picks the default answer/helper models:
#   anthropic   Claude (default when ANTHROPIC_API_KEY is set)
#   groq        free open models on Groq: gpt-oss answers, Qwen judge (a different model family)
#   openrouter  free open models via OpenRouter
# Any model can also be set directly with a provider prefix, e.g. JUDGE_MODEL=gemini:gemini-3.5-flash.
PROVIDER = os.getenv("LLM_PROVIDER", _default_provider())

# Free OpenRouter models, tried in order (OpenRouter falls back when one is rate-limited).
OPENROUTER_MODELS = os.getenv(
    "OPENROUTER_MODELS",
    "nvidia/nemotron-3.5-super-vl:free,google/gemma-4-31b-it:free,openrouter/free",
).split(",")

_DEFAULTS = {
    "anthropic": ("claude-opus-5-5", "claude-haiku-5-5", "claude-sonnet-5-5"),
    "groq": (
        "groq:openai/gpt-oss-120b",
        "groq:openai/gpt-oss-20b",
        # Gemini works too (JUDGE_MODEL=gemini:gemini-3.5-flash), but its free tier allows only
        # ~20 requests/day per model, too few for a 91-question eval. Each Groq model has ~1,000/day.
        "groq:qwen/qwen3.8-27b",
    ),
    "openrouter": (f"openrouter:{OPENROUTER_MODELS[0]}",) * 3,
}
_ANSWER, _HELPER, _JUDGE = _DEFAULTS.get(PROVIDER, _DEFAULTS["anthropic"])


@dataclass(frozen=True)
class Settings:
    corpus_dir: Path = Path(os.getenv("CORPUS_DIR", REPO_ROOT / "company" / "corvane" / "docs"))
    index_dir: Path = Path(os.getenv("INDEX_DIR", PROJECT_DIR / ".index"))
    cache_dir: Path = Path(os.getenv("CACHE_DIR", PROJECT_DIR / ".cache"))

    # Embeddings + reranker run locally (no API key needed for retrieval).
    embed_model: str = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
    rerank_model: str = os.getenv("RERANK_MODEL", "BAAI/bge-reranker-base")
    # Serverless deployment (Vercel): ONNX models instead of PyTorch, and precomputed vectors searched
    # with NumPy instead of a Qdrant folder. Same embedding model, so the vectors are the same.
    model_runtime: str = os.getenv("MODEL_RUNTIME", "torch")  # torch | onnx
    vector_store: str = os.getenv("VECTOR_STORE", "qdrant")  # qdrant | numpy
    onnx_rerank_model: str = os.getenv("ONNX_RERANK_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2")
    model_cache_dir: str | None = os.getenv("MODEL_CACHE_DIR")

    # Answer model, a cheaper helper (query rewriting, HyDE, grading, contextual chunks) and the eval judge.
    provider: str = PROVIDER
    answer_model: str = os.getenv("ANSWER_MODEL", _ANSWER)
    answer_effort: str = os.getenv("ANSWER_EFFORT", "low")
    helper_model: str = os.getenv("HELPER_MODEL", _HELPER)
    judge_model: str = os.getenv("JUDGE_MODEL", _JUDGE)

    # Retrieval defaults (the "production" pipeline chosen from the ablation study).
    top_k: int = int(os.getenv("TOP_K", "5"))
    candidate_k: int = int(os.getenv("CANDIDATE_K", "30"))
    rrf_k: int = 60
    # Below this reranker probability for the best chunk, we refuse instead of calling the LLM.
    min_relevance: float = float(os.getenv("MIN_RELEVANCE", "0.01"))

    extra: dict = field(default_factory=dict)


SETTINGS = Settings()


PROVIDER_KEYS = {
    "groq": ("GROQ_API_KEY",),
    "gemini": ("GEMINI_API_KEY",),
    "openrouter": ("OPENROUTER_API_KEY",),
    "anthropic": ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"),
}


def provider_of(model: str) -> str:
    """`groq:openai/gpt-oss-120b` -> groq. Unprefixed Claude ids use Anthropic; other ids use OpenRouter."""
    prefix = model.split(":", 1)[0]
    if prefix in PROVIDER_KEYS and ":" in model:
        return prefix
    return "anthropic" if model.startswith("claude") else "openrouter"


def has_llm_credentials() -> bool:
    models = (SETTINGS.answer_model, SETTINGS.helper_model, SETTINGS.judge_model)
    return all(any(os.getenv(k) for k in PROVIDER_KEYS[provider_of(m)]) for m in models)
