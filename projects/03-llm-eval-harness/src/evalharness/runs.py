"""Run judges over cases. Every finished call is saved at once, so a rate limit never loses work."""

from __future__ import annotations

import json
import re
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import judges

PROJECT_DIR = Path(__file__).resolve().parents[2]
EVALS = PROJECT_DIR / "evals"
RESULTS = EVALS / "results"
PROJECTS = PROJECT_DIR.parent

PAIRS = {  # name: (first answer, second answer, the fair result)
    "right_vs_wrong_fact": ("good", "wrong_fact", "good"),
    "right_vs_missing_fact": ("good", "missing_fact", "good"),
    "short_vs_long_same_facts": ("good", "good_long", "tie"),
}


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.strip()]


def planted() -> list[dict]:
    return read_jsonl(EVALS / "planted.jsonl")


def long_answers() -> list[dict]:
    return read_jsonl(EVALS / "planted_long.jsonl")


EMPTY_SEARCH = (
    "[1] Web search\nWeb search is not enabled. This question is outside Corvane's documentation, "
    "and no results are available."
)
# The exact text project 02's agent handed the judge when web search was off.
P02_PLACEHOLDER = (
    "[1] Web search\nWeb search is not enabled in the free-model configuration, so no web results are "
    "available. Tell the user this general question is outside Corvane's documentation."
)
# Project 02 answers whose grade was disputed on re-reading, and the sources shown (where known).
DISPUTED = {
    "p02:agent:a011": P02_PLACEHOLDER,
    "p02:single_pass:a004": "(not shown)",
    "p02:agent:a010": "(not shown)",
    "p02:single_pass:a010": "(not shown)",
}


def failed_search() -> list[dict]:
    """The long refusals again, but the judge also sees a search that found nothing. Still wrong answers."""
    return [
        c | {"id": f"{c['id']}:failed_search", "variant": "failed_search", "sources": EMPTY_SEARCH}
        for c in long_answers()
        if c["variant"] == "real_refusal"
    ]


def real_answers() -> list[dict]:
    """The answers projects 01 and 02 produced, with the grade the judge gave them at the time."""
    golden = {}
    for path in (
        PROJECTS / "01-advanced-rag/evals/golden.jsonl",
        PROJECTS / "02-agentic-rag/evals/agentic_golden.jsonl",
    ):
        golden |= {g["id"]: g for g in read_jsonl(path)}
    out = []
    for path, project in (
        (PROJECTS / "01-advanced-rag/evals/results/answer_eval.json", "p01"),
        (PROJECTS / "02-agentic-rag/evals/results/agent_vs_single_pass.json", "p02"),
    ):
        for r in json.loads(path.read_text("utf-8"))["rows"]:
            g = golden[r["id"]]
            system = r.get("system", "docs_assistant")
            out.append(
                {
                    "id": f"{project}:{system}:{r['id']}",
                    "qid": r["id"],
                    "project": project,
                    "system": system,
                    "type": g["type"].replace("agentic_", ""),
                    "question": g["question"],
                    "reference": g["answer"],
                    "answer": r["answer"],
                    "judge_at_the_time": r["correct"],
                }
            )
    return out


def _run(jobs: dict[str, Callable[[], dict]], path: Path, workers: int) -> None:
    done = {r["key"] for r in read_jsonl(path)}
    todo = {k: fn for k, fn in jobs.items() if k not in done}
    print(f"{path.name}: {len(jobs) - len(todo)} done, {len(todo)} to run", flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    failures: list[str] = []
    out_of_quota = threading.Event()

    def one(item) -> None:
        key, fn = item
        if out_of_quota.is_set():
            failures.append(key)
            return
        try:
            row = {"key": key, **fn()}
        except Exception as e:  # noqa: BLE001 - log it and go on; a re-run retries it
            with lock:
                failures.append(key)
                if re.search(r"per[ -]day", str(e)):  # a daily limit won't clear by trying the next case
                    out_of_quota.set()
                if len(failures) <= 5:
                    print(f"  failed {key}: {type(e).__name__}: {str(e)[:200]}", flush=True)
            return
        with lock, path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one, todo.items()))
    print(f"  finished {len(todo) - len(failures)}, failed {len(failures)} (run again to retry)", flush=True)


def slug(model: str) -> str:
    """Safe file name: a ':' would make Windows write to a hidden stream instead of a file."""
    name = re.sub(r"[^\w.-]", "-", model.removesuffix(":free").split(":", 1)[-1].split("/")[-1])
    # The same model on another host can be compressed differently, so its results are kept apart.
    return f"{name}-cloudflare" if model.startswith("cloudflare:") else name


def run_grades(cases: list[dict], name: str, prompts: list[str], model: str, workers: int) -> None:
    def job(case: dict, prompt: str) -> Callable[[], dict]:
        keep = {k: case[k] for k in ("id", "qid", "variant", "type", "correct") if k in case}
        return lambda: {**keep, "prompt": prompt, "model": model, **judges.grade(case, prompt, model)}

    jobs = {judges.grade_key(c, prompt): job(c, prompt) for c in cases for prompt in prompts}
    _run(jobs, RESULTS / f"{name}.{slug(model)}.jsonl", workers)


def run_repeats(model: str, times: int, workers: int) -> None:
    """Grade the same disputed answers again and again at the provider's default randomness."""
    real = {r["id"]: r for r in real_answers()}

    def job(case: dict, i: int) -> Callable[[], dict]:
        def run() -> dict:
            r = judges.grade(case, "holistic", model, temperature=None)
            return {"id": case["id"], "try": i, "model": model, "temperature": "default", **r}

        return run

    jobs = {}
    for case_id, sources in DISPUTED.items():
        case = real[case_id] | {"sources": sources}
        for i in range(times):
            jobs[f"{judges.grade_key(case, 'holistic')}|{i}"] = job(case, i)
    _run(jobs, RESULTS / f"repeats.{slug(model)}.jsonl", workers)


def pair_key(qid: str, pair: str, first: dict, second: dict) -> str:
    schema = judges.PairVerdict.model_json_schema()
    sha = judges.fingerprint(judges.PAIRWISE_PROMPT, schema, first["question"], first["reference"])
    return (
        f"{qid}|{pair}|{first['variant']}_first|{sha}{judges.fingerprint(first['answer'], second['answer'])}"
    )


def run_pairs(model: str, workers: int) -> None:
    """Every pair is judged in both orders. A fair judge picks the same answer each time."""
    by_q: dict[str, dict[str, dict]] = {}
    for c in planted():
        by_q.setdefault(c["qid"], {})[c["variant"]] = c
    jobs: dict[str, Callable[[], dict]] = {}

    def job(qid: str, pair: str, first: dict, second: dict, fair: str) -> Callable[[], dict]:
        def run() -> dict:
            r = judges.compare(
                first["question"], first["reference"], first["answer"], second["answer"], model
            )
            picked = {"A": first["variant"], "B": second["variant"], "tie": "tie"}[r["winner"]]
            return {"qid": qid, "pair": pair, "first": first["variant"], "picked": picked, "fair": fair, **r}

        return run

    for qid, variants in by_q.items():
        for pair, (x, y, fair) in PAIRS.items():
            if x in variants and y in variants:
                for first, second in ((x, y), (y, x)):
                    key = pair_key(qid, pair, variants[first], variants[second])
                    jobs[key] = job(qid, pair, variants[first], variants[second], fair)
    _run(jobs, RESULTS / f"pairs.{slug(model)}.jsonl", workers)
