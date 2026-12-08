"""Agent vs. single-pass RAG: answer quality, routing accuracy, latency and cost on the same questions."""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

from advrag import llm
from advrag.config import SETTINGS, has_llm_credentials
from advrag.evaluate import JUDGE_PROMPT, Verdict, default_workers, load_golden, run_resumable
from advrag.generate import answer as single_pass_answer

from .graph import run as agent_run

PROJECT_DIR = Path(__file__).resolve().parents[2]
EVAL_DIR = PROJECT_DIR / "evals"
RESULTS_DIR = EVAL_DIR / "results"
BASELINE_GOLDEN = PROJECT_DIR.parent / "01-advanced-rag" / "evals" / "golden.jsonl"


def judge(g: dict, answer_text: str, sources: str) -> Verdict:
    qtype = g["type"].replace("agentic_", "")
    return llm.parse(
        JUDGE_PROMPT.format(
            question=g["question"],
            reference=g["answer"],
            qtype=qtype,
            sources=sources or "(not shown)",
            answer=answer_text,
        ),
        Verdict,
        model=SETTINGS.judge_model,
        effort="medium",
    )


def run_system(system: str, g: dict) -> dict:
    before = llm.LEDGER.cost()
    t0 = time.perf_counter()
    if system == "agent":
        out = agent_run(g["question"], g["audience"])
        text, route, steps = out["answer"], out["route"], len(out["trace"])
        sources = "\n\n".join(f"[{i}] {s['title']}\n{s['text']}" for i, s in enumerate(out["sources"], 1))
    else:
        out = single_pass_answer(g["question"], audience=g["audience"])
        text, route, steps = out["answer"], "docs", 1
        sources = "\n\n".join(f"[{s['n']}] {s['title']}\n{s['text']}" for s in out["sources"])
    latency = time.perf_counter() - t0
    v = judge(g, text, sources)
    return {
        "id": g["id"],
        "type": g["type"],
        "system": system,
        "route": route,
        "expected_route": g.get("route"),
        "steps": steps,
        "latency_s": round(latency, 2),
        "usd": round(llm.LEDGER.cost() - before, 5),
        "answer": text,
        **v.model_dump(),
    }


def summarize(rows: list[dict]) -> dict:
    def rate(key: str, sub: list[dict]) -> float:
        return round(sum(r[key] for r in sub) / len(sub), 3) if sub else float("nan")

    out = {}
    for system in ("single_pass", "agent"):
        sub = [r for r in rows if r["system"] == system]
        if not sub:
            continue
        lat = sorted(r["latency_s"] for r in sub)
        out[system] = {
            "n": len(sub),
            "correct": rate("correct", sub),
            "correct_by_type": {
                t: rate("correct", [r for r in sub if r["type"] == t])
                for t in sorted({r["type"] for r in sub})
            },
            "faithful": rate("faithful", sub),
            "latency_p50_s": lat[len(lat) // 2],
            "latency_p95_s": lat[int(0.95 * (len(lat) - 1))],
            "usd_per_question": round(statistics.mean(r["usd"] for r in sub), 5),
            "avg_steps": round(statistics.mean(r["steps"] for r in sub), 1),
        }
    routed = [r for r in rows if r["system"] == "agent" and r.get("expected_route")]
    if routed:
        out["agent"]["routing_accuracy"] = rate(
            "route_ok", [r | {"route_ok": r["route"] == r["expected_route"]} for r in routed]
        )
    return out


def evaluate(
    include_baseline_set: bool = True,
    workers: int | None = None,
    limit: int | None = None,
    allow_partial: bool = False,
) -> dict:
    if not has_llm_credentials():
        raise SystemExit(
            "Add an LLM API key to .env at the repo root (see .env.example) to run this evaluation."
        )
    questions = [
        json.loads(x) for x in (EVAL_DIR / "agentic_golden.jsonl").read_text("utf-8").splitlines() if x
    ]
    if include_baseline_set:
        questions += load_golden(BASELINE_GOLDEN)
    questions = questions[:limit]
    jobs = [(s, g) for g in questions for s in ("single_pass", "agent")]
    rows = run_resumable(
        jobs,
        lambda job: run_system(*job),
        lambda job: f"{job[1]['id']}:{job[0]}",
        RESULTS_DIR / "agent_eval.progress.jsonl",
        workers or default_workers(),
        allow_partial,
    )
    # Compare like with like: keep only questions that both systems finished.
    finished = {r["id"] for r in rows if r["system"] == "agent"} & {
        r["id"] for r in rows if r["system"] == "single_pass"
    }
    rows = [r for r in rows if r["id"] in finished]
    summary = summarize(rows) | {"n_questions": len(finished), "n_planned": len(questions)}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "agent_vs_single_pass.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, indent=2)
    )
    return summary
