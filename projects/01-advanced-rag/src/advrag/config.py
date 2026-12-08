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
    return "openrouter" if os.getenv("OPENROUTER_API_KEY") else "anthropic"


# LLM_PROVIDER=anthropic (Claude, default when ANTHROPIC_API_KEY is set) or openrouter (free open models).
PROVIDER = os.getenv("LLM_PROVIDER", _default_provider())

# Free OpenRouter models, tried in order (OpenRouter falls back when one is rate-limited).
OPENROUTER_MODELS = os.getenv(
    "OPENROUTER_MODELS",
    "nvidia/nemotron-3.5-super-vl:free,google/gemma-4-31b-it:free,openrouter/free",
).split(",")
_OR = OPENROUTER_MODELS[0]


@dataclass(frozen=True)
class Settings:
    corpus_dir: Path = Path(os.getenv("CORPUS_DIR", REPO_ROOT / "company" / "corvane" / "docs"))
    index_dir: Path = Path(os.getenv("INDEX_DIR", PROJECT_DIR / ".index"))
    cache_dir: Path = Path(os.getenv("CACHE_DIR", PROJECT_DIR / ".cache"))

    # Embeddings + reranker run locally (no API key needed for retrieval).
    embed_model: str = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
    rerank_model: str = os.getenv("RERANK_MODEL", "BAAI/bge-reranker-base")

    # Answer model, a cheaper helper (query rewriting, HyDE, grading, contextual chunks) and the eval judge.
    provider: str = PROVIDER
    answer_model: str = os.getenv("ANSWER_MODEL", "claude-opus-5-5" if PROVIDER == "anthropic" else _OR)
    answer_effort: str = os.getenv("ANSWER_EFFORT", "low")
    helper_model: str = os.getenv("HELPER_MODEL", "claude-haiku-5-5" if PROVIDER == "anthropic" else _OR)
    judge_model: str = os.getenv("JUDGE_MODEL", "claude-sonnet-5-5" if PROVIDER == "anthropic" else _OR)

    # Retrieval defaults (the "production" pipeline chosen from the ablation study).
    top_k: int = int(os.getenv("TOP_K", "5"))
    candidate_k: int = int(os.getenv("CANDIDATE_K", "30"))
    rrf_k: int = 60
    # Below this reranker probability for the best chunk, we refuse instead of calling the LLM.
    min_relevance: float = float(os.getenv("MIN_RELEVANCE", "0.01"))

    extra: dict = field(default_factory=dict)


SETTINGS = Settings()


def has_llm_credentials() -> bool:
    if PROVIDER == "openrouter":
        return bool(os.getenv("OPENROUTER_API_KEY"))
    return bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"))
