"""Indexing and retrieval: dense (Qdrant), keyword (BM25), hybrid (RRF), query transforms, reranking.

Every technique is a flag on RetrievalConfig, so the ablation study can switch them on one at a time.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import TYPE_CHECKING

import numpy as np
from rank_bm25 import BM25Okapi

from . import llm
from .chunking import Chunk, chunk
from .config import SETTINGS
from .corpus import Document, load_corpus

if TYPE_CHECKING:
    from qdrant_client import QdrantClient

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "can",
    "do",
    "does",
    "for",
    "from",
    "how",
    "i",
    "if",
    "in",
    "is",
    "it",
    "its",
    "my",
    "of",
    "on",
    "or",
    "our",
    "the",
    "to",
    "was",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "will",
    "with",
    "you",
    "your",
    "we",
    "us",
    "this",
    "that",
    "there",
}


# ---------------------------------------------------------------- configuration
@dataclass(frozen=True)
class RetrievalConfig:
    name: str = "production"
    chunking: str = "markdown"  # fixed | markdown | parent_child
    contextual: bool = False  # LLM-written context prepended to each chunk before indexing
    mode: str = "hybrid"  # dense | bm25 | hybrid
    query_transform: str = "none"  # none | multi_query | hyde
    rerank: bool = True
    top_k: int = SETTINGS.top_k
    candidate_k: int = SETTINGS.candidate_k

    @property
    def needs_llm(self) -> bool:
        return self.contextual or self.query_transform != "none"

    @property
    def index_key(self) -> str:
        return f"{self.chunking}{'_ctx' if self.contextual else ''}"


DEFAULT_CONFIG = RetrievalConfig()


@dataclass
class Hit:
    chunk: Chunk
    score: float  # fused (RRF) or single-retriever score
    relevance: float | None = None  # reranker probability in [0, 1]


# ---------------------------------------------------------------- models (loaded once)
@lru_cache(maxsize=1)
def embedder():
    if SETTINGS.model_runtime == "onnx":
        from fastembed import TextEmbedding

        return TextEmbedding(SETTINGS.embed_model, cache_dir=SETTINGS.model_cache_dir)
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(SETTINGS.embed_model)


@lru_cache(maxsize=1)
def reranker():
    if SETTINGS.model_runtime == "onnx":
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        return TextCrossEncoder(SETTINGS.onnx_rerank_model, cache_dir=SETTINGS.model_cache_dir)
    from sentence_transformers import CrossEncoder

    return CrossEncoder(SETTINGS.rerank_model, max_length=512)


def embed(texts: list[str], is_query: bool = False) -> np.ndarray:
    prefix = BGE_QUERY_PREFIX if is_query and "bge" in SETTINGS.embed_model.lower() else ""
    texts = [prefix + t for t in texts]
    if SETTINGS.model_runtime == "onnx":
        vecs = np.array(list(embedder().embed(texts, batch_size=32)), dtype=np.float32)
        return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
    return embedder().encode(texts, normalize_embeddings=True, batch_size=32)


def rerank_scores(query: str, texts: list[str]) -> np.ndarray:
    """Cross-encoder relevance probabilities in [0, 1]."""
    if SETTINGS.model_runtime == "onnx":
        logits = np.array(list(reranker().rerank(query, texts)), dtype=np.float32)
        return 1 / (1 + np.exp(-logits))
    return np.asarray(reranker().predict([(query, t) for t in texts]))


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9_]+(?:[.\-][a-z0-9_]+)*", text.lower()) if t not in STOPWORDS]


# ---------------------------------------------------------------- contextual retrieval
CONTEXT_PROMPT = """<document title="{title}">
{doc}
</document>

Here is a chunk from the document above:
<chunk>
{chunk}
</chunk>

Write one or two short sentences that situate this chunk within the whole document, to improve search \
retrieval of the chunk. Mention the product area and what the chunk is about. Answer with only the sentences."""


def add_context(chunks: list[Chunk], docs: list[Document]) -> list[Chunk]:
    """Anthropic-style contextual retrieval. Results are cached on disk, so this runs once per chunk."""
    cache_file = SETTINGS.cache_dir / "contextual_chunks.json"
    cache: dict[str, str] = json.loads(cache_file.read_text("utf-8")) if cache_file.exists() else {}
    by_id = {d.id: d for d in docs}

    def key(c: Chunk) -> str:
        return hashlib.sha256(f"{SETTINGS.helper_model}|{c.text}".encode()).hexdigest()[:16]

    todo = [c for c in chunks if key(c) not in cache]

    def work(c: Chunk) -> tuple[str, str]:
        doc = by_id[c.doc_id]
        prompt = CONTEXT_PROMPT.format(title=doc.title, doc=doc.text, chunk=c.text)
        return key(c), llm.complete(prompt, model=SETTINGS.helper_model, max_tokens=200, effort="low")

    if todo:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for k, ctx in pool.map(work, todo):
                cache[k] = ctx
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(cache, indent=1), "utf-8")
    return [replace(c, text=f"{cache[key(c)]}\n\n{c.text}") for c in chunks]


# ---------------------------------------------------------------- index
class Index:
    """One chunking strategy indexed two ways: dense vectors (Qdrant, or NumPy when serverless) and BM25."""

    _qdrant: QdrantClient | None = None

    def __init__(self, key: str, chunks: list[Chunk]):
        self.key = key
        self.chunks = chunks
        self.by_id = {c.id: c for c in chunks}
        self.bm25 = BM25Okapi([tokenize(c.text) for c in chunks])
        self.collection = f"corvane_{key}"
        self._build_dense()

    @classmethod
    def qdrant(cls) -> QdrantClient:
        from qdrant_client import QdrantClient

        with _LOCK:  # local Qdrant allows one client per folder; share it across threads
            if cls._qdrant is None:
                SETTINGS.index_dir.mkdir(parents=True, exist_ok=True)
                cls._qdrant = QdrantClient(path=str(SETTINGS.index_dir / "qdrant"))
                atexit.register(cls._qdrant.close)
        return cls._qdrant

    def _fingerprint(self) -> str:
        h = hashlib.sha256(SETTINGS.embed_model.encode())
        for c in self.chunks:
            h.update(c.id.encode())
            h.update(c.text.encode())
        return h.hexdigest()[:16]

    def _build_dense(self) -> None:
        if SETTINGS.vector_store == "numpy":
            return self._build_numpy()
        from qdrant_client import models

        q = self.qdrant()
        fp_file = SETTINGS.index_dir / f"{self.collection}.fingerprint"
        fp = self._fingerprint()
        if q.collection_exists(self.collection) and fp_file.exists() and fp_file.read_text() == fp:
            return  # index is up to date
        vectors = embed([c.text for c in self.chunks])
        if q.collection_exists(self.collection):
            q.delete_collection(self.collection)
        q.create_collection(
            self.collection,
            vectors_config=models.VectorParams(size=vectors.shape[1], distance=models.Distance.COSINE),
        )
        q.upsert(
            self.collection,
            points=[
                models.PointStruct(
                    id=i, vector=v.tolist(), payload={"chunk_id": c.id, "audience": c.audience}
                )
                for i, (c, v) in enumerate(zip(self.chunks, vectors, strict=True))
            ],
        )
        fp_file.write_text(fp)

    def _build_numpy(self) -> None:
        """Vectors in one .npz file, precomputed by `advrag export-vectors` (read-only at serve time)."""
        path = SETTINGS.index_dir / f"{self.collection}.npz"
        fp = self._fingerprint()
        if path.exists():
            data = np.load(path)
            if str(data["fingerprint"]) == fp:
                self.vectors = data["vectors"].astype(np.float32)
                return
        self.vectors = np.asarray(embed([c.text for c in self.chunks]), dtype=np.float32)
        SETTINGS.index_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, vectors=self.vectors, fingerprint=np.array(fp))

    def dense(self, query_vec: np.ndarray, k: int, audience: str) -> list[tuple[str, float]]:
        if SETTINGS.vector_store == "numpy":
            scores = self.vectors @ np.asarray(query_vec, dtype=np.float32)
            out = []
            for i in np.argsort(-scores):
                if audience == "public" and self.chunks[i].audience != "public":
                    continue
                out.append((self.chunks[i].id, float(scores[i])))
                if len(out) == k:
                    break
            return out
        from qdrant_client import models

        flt = None
        if audience == "public":
            flt = models.Filter(
                must=[models.FieldCondition(key="audience", match=models.MatchValue(value="public"))]
            )
        res = self.qdrant().query_points(self.collection, query=query_vec.tolist(), limit=k, query_filter=flt)
        return [(p.payload["chunk_id"], p.score) for p in res.points]

    def keyword(self, query: str, k: int, audience: str) -> list[tuple[str, float]]:
        scores = self.bm25.get_scores(tokenize(query))
        order = np.argsort(-scores)
        out = []
        for i in order:
            c = self.chunks[i]
            if audience == "public" and c.audience != "public":
                continue
            if scores[i] <= 0:
                break
            out.append((c.id, float(scores[i])))
            if len(out) == k:
                break
        return out


_INDEXES: dict[str, Index] = {}
_LOCK = threading.RLock()


def corpus() -> list[Document]:
    return load_corpus(SETTINGS.corpus_dir)


def get_index(cfg: RetrievalConfig) -> Index:
    with _LOCK:  # eval workers and API requests may ask for the same index at once
        if cfg.index_key not in _INDEXES:
            docs = corpus()
            chunks = chunk(docs, cfg.chunking)
            if cfg.contextual:
                chunks = add_context(chunks, docs)
            _INDEXES[cfg.index_key] = Index(cfg.index_key, chunks)
        return _INDEXES[cfg.index_key]


# ---------------------------------------------------------------- query transforms
MULTI_QUERY_PROMPT = """You help search the documentation of Corvane, a payments API company.
Rewrite the user's question as {n} different search queries that would find the answer in the docs. \
Use the vocabulary the docs would use (API terms, product names). One query per line, no numbering.

Question: {q}"""

HYDE_PROMPT = """Write a short passage (3-5 sentences) from the documentation of a payments API company that \
would answer the question below. Use a documentation style with concrete terms. It is fine to guess details.

Question: {q}"""


def expand_query(query: str, transform: str) -> tuple[list[str], list[str]]:
    """Return (dense_queries, keyword_queries)."""
    if transform == "multi_query":
        out = llm.complete(
            MULTI_QUERY_PROMPT.format(n=3, q=query), model=SETTINGS.helper_model, max_tokens=300
        )
        rewrites = [line.strip("-• ").strip() for line in out.splitlines() if line.strip()][:3]
        qs = [query, *rewrites]
        return qs, qs
    if transform == "hyde":
        passage = llm.complete(HYDE_PROMPT.format(q=query), model=SETTINGS.helper_model, max_tokens=400)
        return [query, passage], [query]
    return [query], [query]


# ---------------------------------------------------------------- retrieval
def rrf(rank_lists: list[list[str]], k: int = SETTINGS.rrf_k) -> list[tuple[str, float]]:
    """Reciprocal rank fusion: score = sum over lists of 1 / (k + rank)."""
    scores: dict[str, float] = {}
    for ranks in rank_lists:
        for r, cid in enumerate(ranks, start=1):
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + r)
    return sorted(scores.items(), key=lambda x: -x[1])


def retrieve(query: str, cfg: RetrievalConfig | None = None, audience: str = "public") -> list[Hit]:
    """audience='public' searches only public docs; 'internal' (support staff) searches everything."""
    cfg = cfg or DEFAULT_CONFIG
    idx = get_index(cfg)
    dense_qs, kw_qs = expand_query(query, cfg.query_transform)

    lists: list[list[str]] = []
    if cfg.mode in ("dense", "hybrid"):
        vecs = embed(dense_qs, is_query=True)
        if cfg.query_transform == "hyde":  # the HyDE passage is a document, not a query: no query prefix
            vecs[1:] = embed(dense_qs[1:], is_query=False)
        lists += [[cid for cid, _ in idx.dense(v, cfg.candidate_k, audience)] for v in vecs]
    if cfg.mode in ("bm25", "hybrid"):
        lists += [[cid for cid, _ in idx.keyword(q, cfg.candidate_k, audience)] for q in kw_qs]

    fused = (
        rrf(lists)
        if len(lists) > 1
        else [(cid, 1.0 / (SETTINGS.rrf_k + r)) for r, cid in enumerate(lists[0], 1)]
    )
    hits = [Hit(idx.by_id[cid], s) for cid, s in fused[: cfg.candidate_k]]

    if cfg.chunking == "parent_child":  # several children of the same parent -> keep the best one
        seen, unique = set(), []
        for h in hits:
            pid = h.chunk.meta.get("parent_id", h.chunk.id)
            if pid not in seen:
                seen.add(pid)
                unique.append(h)
        hits = unique

    if cfg.rerank and hits:
        probs = rerank_scores(query, [h.chunk.context_text[:2000] for h in hits])
        for h, p in zip(hits, probs, strict=True):
            h.relevance = float(p)
        hits.sort(key=lambda h: -(h.relevance or 0.0))
    return hits[: cfg.top_k]


def ranked_doc_ids(hits: list[Hit]) -> list[str]:
    out: list[str] = []
    for h in hits:
        if h.chunk.doc_id not in out:
            out.append(h.chunk.doc_id)
    return out
