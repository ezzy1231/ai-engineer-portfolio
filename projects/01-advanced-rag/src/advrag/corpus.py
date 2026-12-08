"""Load the Corvane knowledge base: Markdown files with YAML front matter."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Document:
    id: str
    title: str
    category: str
    audience: str  # "public" or "internal"
    path: str  # canonical docs path, shown in citations
    last_updated: str
    text: str  # Markdown body without front matter


def parse_markdown(raw: str, fallback_id: str) -> Document:
    meta: dict = {}
    body = raw
    if raw.startswith("---"):
        _, fm, body = raw.split("---", 2)
        meta = yaml.safe_load(fm) or {}
    return Document(
        id=str(meta.get("id", fallback_id)),
        title=str(meta.get("title", fallback_id)),
        category=str(meta.get("category", "general")),
        audience=str(meta.get("audience", "public")),
        path=str(meta.get("path", f"/docs/{fallback_id}")),
        last_updated=str(meta.get("last_updated", "")),
        text=body.strip(),
    )


def load_corpus(corpus_dir: Path) -> list[Document]:
    docs = [parse_markdown(p.read_text(encoding="utf-8"), p.stem) for p in sorted(corpus_dir.rglob("*.md"))]
    ids = [d.id for d in docs]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate document ids in corpus")
    return docs
