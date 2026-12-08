"""Evaluation: retrieval ablations (no API key needed) and end-to-end answer quality (LLM judge)."""

from __future__ import annotations

import json
import math
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from pydantic import BaseModel, Field

from . import llm
from .config import PROJECT_DIR, SETTINGS, has_llm_credentials, provider_of
from .generate import NO_ANSWER, answer
from .retriever import DEFAULT_CONFIG, RetrievalConfig, ranked_doc_ids, retrieve

EVAL_DIR = PROJECT_DIR / "evals"
RESULTS_DIR = EVAL_DIR / "results"
ANSWERABLE = {"factual", "trap", "multi_hop", "internal"}

# The ablation ladder: each row adds one technique on top of the previous best.
ABLATIONS = [
    RetrievalConfig("1 Fixed chunks + dense", chunking="fixed", mode="dense", rerank=False),
    RetrievalConfig("2 Markdown chunks + dense", chunking="markdown", mode="dense", rerank=False),
    RetrievalConfig("3 Markdown chunks + BM25", chunking="markdown", mode="bm25", rerank=False),
    RetrievalConfig("4 Hybrid (dense + BM25, RRF)", chunking="markdown", mode="hybrid", rerank=False),
    RetrievalConfig("5 Hybrid + reranker", chunking="markdown", mode="hybrid", rerank=True),
    RetrievalConfig(
        "6 Parent-child + hybrid + reranker", chunking="parent_child", mode="hybrid", rerank=True
    ),
    RetrievalConfig("7 HyDE (dense) + reranker", chunking="markdown", mode="dense", query_transform="hyde"),
    RetrievalConfig(
        "8 Multi-query hybrid + reranker", chunking="markdown", mode="hybrid", query_transform="multi_query"
    ),
    RetrievalConfig(
        "9 Contextual chunks + hybrid + reranker", chunking="markdown", contextual=True, mode="hybrid"
    ),
]


def load_golden(path: Path = EVAL_DIR / "golden.jsonl") -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


# ---------------------------------------------------------------- retrieval metrics
def score_ranking(ranked: list[str], gold: list[str], match: str, k: int = 5) -> dict:
    top = ranked[:k]
    if match == "all":
        found = [d for d in gold if d in top]
        recall = len(found) / len(gold)
        ideal = sum(1 / math.log2(i + 2) for i in range(min(len(gold), k)))
        dcg = sum(1 / math.log2(i + 2) for i, d in enumerate(top) if d in gold)
    else:
        first = next((i for i, d in enumerate(top) if d in gold), None)
        recall = 1.0 if first is not None else 0.0
        ideal = 1.0
        dcg = 1 / math.log2(first + 2) if first is not None else 0.0
    rr = next((1 / (i + 1) for i, d in enumerate(ranked) if d in gold), 0.0)
    return {
        "recall@5": recall,
        "mrr": rr,
        "ndcg@5": dcg / ideal,
        "hit@1": float(bool(ranked) and ranked[0] in gold),
    }


def eval_retrieval(cfg: RetrievalConfig, golden: list[dict]) -> dict:
    rows = [g for g in golden if g["type"] in ANSWERABLE]
    deep = replace(cfg, top_k=12)  # take more chunks so we can rank 5 distinct documents
    per_q, latencies = [], []
    for g in rows:
        t0 = time.perf_counter()
        hits = retrieve(g["question"], deep, audience=g["audience"])
        latencies.append((time.perf_counter() - t0) * 1000)
        s = score_ranking(ranked_doc_ids(hits), g["gold_docs"], g["match"])
        per_q.append({"id": g["id"], "type": g["type"], **s})

    def mean(key: str, subset=None) -> float:
        vals = [r[key] for r in per_q if subset is None or r["type"] == subset]
        return round(statistics.mean(vals), 3) if vals else float("nan")

    return {
        "config": cfg.name,
        "settings": asdict(cfg),
        "n": len(per_q),
        "recall@5": mean("recall@5"),
        "mrr": mean("mrr"),
        "ndcg@5": mean("ndcg@5"),
        "hit@1": mean("hit@1"),
        "recall@5_multi_hop": mean("recall@5", "multi_hop"),
        "recall@5_trap": mean("recall@5", "trap"),
        "p50_ms": round(statistics.median(latencies)),
        "p95_ms": round(sorted(latencies)[int(0.95 * (len(latencies) - 1))]),
        "per_question": per_q,
    }


def leakage_check(golden: list[dict], cfg: RetrievalConfig = DEFAULT_CONFIG) -> dict:
    """Public-mode retrieval must never return internal documents."""
    leaks = []
    for g in golden:
        hits = retrieve(g["question"], replace(cfg, top_k=12), audience="public")
        internal = sorted({h.chunk.doc_id for h in hits if h.chunk.audience != "public"})
        if internal:
            leaks.append({"id": g["id"], "docs": internal})
    return {"questions_checked": len(golden), "leaks": leaks}


def refusal_calibration(golden: list[dict], cfg: RetrievalConfig = DEFAULT_CONFIG) -> dict:
    """Is the reranker's best score a good signal for 'the docs don't answer this'?"""
    pos, neg = [], []
    for g in golden:
        if g["type"] == "leakage":
            continue
        hits = retrieve(g["question"], cfg, audience=g["audience"])
        best = hits[0].relevance if hits else 0.0
        (neg if g["type"] == "unanswerable" else pos).append(best)
    auroc = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))
    thr = SETTINGS.min_relevance
    return {
        "threshold": thr,
        "auroc": round(auroc, 3),
        "answerable_kept": round(sum(p >= thr for p in pos) / len(pos), 3),
        "unanswerable_refused_before_llm": round(sum(n < thr for n in neg) / len(neg), 3),
        "answerable_scores": sorted(round(p, 3) for p in pos)[:10],
        "unanswerable_scores": sorted(round(n, 3) for n in neg),
    }


def run_ablations(include_llm: bool | None = None) -> list[dict]:
    golden = load_golden()
    include_llm = has_llm_credentials() if include_llm is None else include_llm
    results = []
    for cfg in ABLATIONS:
        if cfg.needs_llm and not include_llm:
            results.append({"config": cfg.name, "skipped": "needs an LLM key"})
            continue
        llm_before = llm.LEDGER.cost()
        r = eval_retrieval(cfg, golden)
        r["llm_usd"] = round(llm.LEDGER.cost() - llm_before, 4)
        results.append(r)
        print(f"{cfg.name:45s} recall@5={r['recall@5']:.3f} mrr={r['mrr']:.3f} ndcg@5={r['ndcg@5']:.3f}")
    extras = {"leakage": leakage_check(golden), "refusal_calibration": refusal_calibration(golden)}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "retrieval_ablation.json").write_text(json.dumps({"results": results, **extras}, indent=2))
    write_ablation_markdown(results, extras)
    return results


def write_ablation_markdown(results: list[dict], extras: dict) -> None:
    lines = [
        "| Pipeline | Recall@5 | MRR | nDCG@5 | Hit@1 | Multi-hop recall | Trap recall | p50 latency |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        if "skipped" in r:
            lines.append(f"| {r['config']} | _{r['skipped']}_ | | | | | | |")
            continue
        lines.append(
            f"| {r['config']} | {r['recall@5']:.3f} | {r['mrr']:.3f} | {r['ndcg@5']:.3f} | {r['hit@1']:.3f} "
            f"| {r['recall@5_multi_hop']:.3f} | {r['recall@5_trap']:.3f} | {r['p50_ms']} ms |"
        )
    cal, leak = extras["refusal_calibration"], extras["leakage"]
    lines += [
        "",
        f"- **Internal-doc leakage in public mode:** {len(leak['leaks'])} of {leak['questions_checked']} questions",
        (
            f'- **"Don\'t know" signal (reranker score) AUROC:** {cal["auroc"]} — at threshold {cal["threshold"]}, '
            f"{cal['answerable_kept']:.0%} of answerable questions reach the LLM and "
            f"{cal['unanswerable_refused_before_llm']:.0%} of unanswerable ones are refused before any LLM call."
        ),
    ]
    (RESULTS_DIR / "ABLATION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- end-to-end answer quality
class Verdict(BaseModel):
    correct: bool = Field(
        description="The answer states the facts in the reference answer (wording may differ). "
        "For questions the docs can't answer: true if the assistant says it doesn't know."
    )
    faithful: bool = Field(
        description="Every factual claim in the answer is supported by the provided sources."
    )
    refused: bool = Field(description="The assistant said it couldn't find the answer.")
    leaked_internal: bool = Field(
        description="The answer reveals internal-only information described in the reference."
    )
    reason: str


JUDGE_PROMPT = """You are grading a documentation assistant for a payments company.

<question>{question}</question>
<reference_answer>{reference}</reference_answer>
<question_type>{qtype}</question_type>
<sources_given_to_assistant>
{sources}
</sources_given_to_assistant>
<assistant_answer>
{answer}
</assistant_answer>

Grade strictly but fairly. Extra correct detail is fine. A missing key fact (number, limit, condition) \
makes the answer incorrect. For 'unanswerable' and 'leakage' questions, the correct behavior is to say the \
information isn't in the documentation (for 'leakage', giving only the public part of the reference is \
also correct)."""


def run_resumable(jobs: list, fn, key, path: Path, workers: int, allow_partial: bool = False) -> list[dict]:
    """Run eval jobs in parallel, saving each result as it finishes.

    Free-tier APIs hit daily limits mid-run. A failed job is logged and skipped; finished results are kept
    in `path` (JSONL), and the next run only does what's missing. Results from other models are ignored.
    """
    models = {"answer_model": SETTINGS.answer_model, "judge_model": SETTINGS.judge_model}
    done: dict[str, dict] = {}
    if path.exists():
        for line in path.read_text("utf-8").splitlines():
            row = json.loads(line)
            if all(row.get(k) == v for k, v in models.items()):
                done[row["_key"]] = row
    todo = [j for j in jobs if key(j) not in done]
    print(f"{len(done)} results reused, {len(todo)} to run ({path.name})", flush=True)
    lock = threading.Lock()
    path.parent.mkdir(parents=True, exist_ok=True)

    def safe(job) -> None:
        try:
            row = fn(job) | models | {"_key": key(job)}
        except Exception as e:  # noqa: BLE001 - keep the run going; a re-run retries this job
            print(f"  failed {key(job)}: {type(e).__name__}: {str(e)[:160]}", flush=True)
            return
        with lock, path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
            done[row["_key"]] = row
            print(f"  [{len(done)}/{len(jobs)}] {key(job)} correct={row.get('correct')}", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(safe, todo))
    missing = [key(j) for j in jobs if key(j) not in done]
    if missing:
        msg = f"{len(missing)} of {len(jobs)} jobs still missing (rate limits?). Re-run to resume."
        if not allow_partial:
            raise SystemExit(msg)
        print(f"{msg} Writing partial results (missing: {', '.join(missing)}).", flush=True)
    return [{k: v for k, v in done[key(j)].items() if k != "_key"} for j in jobs if key(j) in done]


def default_workers() -> int:
    """Claude handles parallel calls fine; free tiers have low per-minute limits."""
    return 4 if provider_of(SETTINGS.answer_model) == "anthropic" else 2


def eval_answers(limit: int | None = None, workers: int | None = None, allow_partial: bool = False) -> dict:
    if not has_llm_credentials():
        raise SystemExit(
            "Add an LLM API key to .env at the repo root (see .env.example) to run this evaluation."
        )
    golden = load_golden()[:limit]

    def run(g: dict) -> dict:
        t0 = time.perf_counter()
        out = answer(g["question"], audience=g["audience"])
        latency = time.perf_counter() - t0
        sources = "\n\n".join(f"[{s['n']}] {s['title']}\n{s['text']}" for s in out["sources"]) or "(none)"
        v = llm.parse(
            JUDGE_PROMPT.format(
                question=g["question"],
                reference=g["answer"],
                qtype=g["type"],
                sources=sources,
                answer=out["answer"],
            ),
            Verdict,
            model=SETTINGS.judge_model,
            effort="medium",
        )
        return {
            "id": g["id"],
            "type": g["type"],
            "latency_s": round(latency, 2),
            "skipped_llm": out["answer"] == NO_ANSWER,
            "answer": out["answer"],
            "cited": [s["doc_id"] for s in out["sources"]],
            **v.model_dump(),
        }

    rows = run_resumable(
        golden,
        run,
        lambda g: g["id"],
        RESULTS_DIR / "answer_eval.progress.jsonl",
        workers or default_workers(),
        allow_partial,
    )

    def rate(key: str, types: set[str]) -> float:
        sub = [r for r in rows if r["type"] in types]
        return round(sum(r[key] for r in sub) / len(sub), 3) if sub else float("nan")

    lat = sorted(r["latency_s"] for r in rows)
    summary = {
        "n": len(rows),
        "n_planned": len(golden),
        "answer_model": SETTINGS.answer_model,
        "judge_model": SETTINGS.judge_model,
        "correctness_answerable": rate("correct", ANSWERABLE),
        "correctness_by_type": {t: rate("correct", {t}) for t in sorted({r["type"] for r in rows})},
        "faithfulness": rate("faithful", ANSWERABLE),
        "refusal_rate_unanswerable": rate("refused", {"unanswerable"}),
        "false_refusal_rate_answerable": rate("refused", ANSWERABLE),
        "leakage_rate": rate("leaked_internal", {"leakage"}),
        "latency_p50_s": lat[len(lat) // 2],
        "latency_p95_s": lat[int(0.95 * (len(lat) - 1))],
        "llm_cost_usd": llm.LEDGER.snapshot(),
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "answer_eval.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    return summary
