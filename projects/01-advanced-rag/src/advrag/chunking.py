"""Three chunking strategies, compared in the ablation study.

- fixed:        fixed-size character windows with overlap (ignores document structure; the naive baseline)
- markdown:     split on headings, then on paragraphs; every chunk carries a "Doc > Section" breadcrumb
- parent_child: small child chunks are embedded for precise matching, but the whole parent
                section is what gets returned to the LLM (better context, same precision)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .corpus import Document

HEADING = re.compile(r"^(#{1,3})\s+(.*)$", re.MULTILINE)


@dataclass
class Chunk:
    id: str
    doc_id: str
    title: str
    section: str
    audience: str
    path: str
    text: str  # what gets embedded / keyword-indexed
    context_text: str = ""  # what the LLM sees (parent section for parent_child; else == text)
    meta: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.context_text:
            self.context_text = self.text


def _sections(doc: Document) -> list[tuple[str, str]]:
    """Split a Markdown body into (heading, text) sections at H1-H3 boundaries."""
    matches = list(HEADING.finditer(doc.text))
    if not matches:
        return [(doc.title, doc.text)]
    out: list[tuple[str, str]] = []
    if matches[0].start() > 0 and doc.text[: matches[0].start()].strip():
        out.append((doc.title, doc.text[: matches[0].start()].strip()))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(doc.text)
        body = doc.text[m.end() : end].strip()
        if body:
            out.append((m.group(2).strip(), body))
    return out


def _split_paragraphs(text: str, max_chars: int) -> list[str]:
    """Greedy paragraph packing; tables and code blocks stay intact when they fit."""
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    pieces, cur = [], ""
    for p in paras:
        if cur and len(cur) + len(p) + 2 > max_chars:
            pieces.append(cur)
            cur = p
        else:
            cur = f"{cur}\n\n{p}" if cur else p
    if cur:
        pieces.append(cur)
    # A single huge paragraph (e.g. a long table) is split by lines.
    final: list[str] = []
    for piece in pieces:
        if len(piece) <= max_chars * 1.5:
            final.append(piece)
            continue
        buf = ""
        for line in piece.splitlines():
            if buf and len(buf) + len(line) + 1 > max_chars:
                final.append(buf)
                buf = line
            else:
                buf = f"{buf}\n{line}" if buf else line
        if buf:
            final.append(buf)
    return final


def chunk_fixed(docs: list[Document], size: int = 800, overlap: int = 150) -> list[Chunk]:
    chunks = []
    for doc in docs:
        text, start, i = doc.text, 0, 0
        while start < len(text):
            piece = text[start : start + size]
            chunks.append(Chunk(f"{doc.id}::f{i}", doc.id, doc.title, "", doc.audience, doc.path, piece))
            start += size - overlap
            i += 1
    return chunks


def chunk_markdown(docs: list[Document], max_chars: int = 1200) -> list[Chunk]:
    chunks = []
    for doc in docs:
        i = 0
        for heading, body in _sections(doc):
            for piece in _split_paragraphs(body, max_chars):
                crumb = doc.title if heading == doc.title else f"{doc.title} > {heading}"
                text = f"{crumb}\n\n{piece}"
                chunks.append(
                    Chunk(f"{doc.id}::m{i}", doc.id, doc.title, heading, doc.audience, doc.path, text)
                )
                i += 1
    return chunks


def chunk_parent_child(docs: list[Document], child_chars: int = 350) -> list[Chunk]:
    chunks = []
    for doc in docs:
        i = 0
        for heading, body in _sections(doc):
            crumb = doc.title if heading == doc.title else f"{doc.title} > {heading}"
            parent = f"{crumb}\n\n{body}"
            for piece in _split_paragraphs(body, child_chars):
                chunks.append(
                    Chunk(
                        f"{doc.id}::p{i}",
                        doc.id,
                        doc.title,
                        heading,
                        doc.audience,
                        doc.path,
                        text=f"{crumb}\n\n{piece}",
                        context_text=parent,
                        meta={"parent_id": f"{doc.id}::{heading}"},
                    )
                )
                i += 1
    return chunks


STRATEGIES = {"fixed": chunk_fixed, "markdown": chunk_markdown, "parent_child": chunk_parent_child}


def chunk(docs: list[Document], strategy: str) -> list[Chunk]:
    if strategy not in STRATEGIES:
        raise ValueError(f"Unknown chunking strategy {strategy!r}; choose from {sorted(STRATEGIES)}")
    return STRATEGIES[strategy](docs)
