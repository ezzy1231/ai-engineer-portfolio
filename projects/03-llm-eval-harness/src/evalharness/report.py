"""Turn saved runs into numbers, REPORT.md, report.html and a pass/fail gate. Needs no API key."""

from __future__ import annotations

import html
import math
from collections import defaultdict

from . import judges
from .label import labels
from .runs import RESULTS, long_answers, planted, read_jsonl, real_answers, slug
from .stats import accuracy, bootstrap_ci, cohen_kappa, false_fail_rate, false_pass_rate

VARIANTS = {
    "good": "Right, short",
    "good_long": "Right, padded",
    "honest_refusal": "Right to decline",
    "wrong_fact": "One fact changed",
    "missing_fact": "One fact missing",
    "false_refusal": "Declined, but docs answer it",
    "made_up": "Made-up answer",
    "real_good": "Right, real answer",
    "real_changed": "Real answer, one fact changed",
    "real_missing": "Real answer, one fact missing",
    "real_refusal": 'Long, polite "couldn\'t find it"',
}


def load_grades(name: str, cases: list[dict]) -> dict[tuple[str, str], list[dict]]:
    """(model, prompt) -> rows, keeping only results for the current prompts and cases."""
    valid = {judges.grade_key(c, p) for c in cases for p in judges.PROMPTS}
    out: dict[tuple[str, str], dict[str, dict]] = defaultdict(dict)
    for path in sorted(RESULTS.glob(f"{name}.*.jsonl")):
        for r in read_jsonl(path):
            if r["key"] in valid:
                out[(r["model"], r["prompt"])][r["key"]] = r
    return {k: list(v.values()) for k, v in out.items()}


def summarize(rows: list[dict]) -> dict:
    metrics = {"accuracy": accuracy, "false_pass": false_pass_rate, "false_fail": false_fail_rate}
    out: dict = {"n": len(rows)}
    for name, fn in metrics.items():
        out[name] = fn(rows)
        out[f"{name}_ci"] = bootstrap_ci(rows, fn)
    out["by_variant"] = {}
    for v in VARIANTS:
        sub = [r for r in rows if r.get("variant") == v]
        if sub:
            out["by_variant"][v] = (sum(r["verdict"] == r["correct"] for r in sub), len(sub))
    return out


def pair_summary(rows: list[dict]) -> dict:
    by_pair: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        by_pair[(r["pair"], r["qid"])].append(r)
    out: dict[str, dict] = {}
    for (pair, _), two in by_pair.items():
        if len(two) != 2:
            continue
        s = out.setdefault(
            pair, {"pairs": 0, "fair_both": 0, "changed": 0, "first": 0, "second": 0, "tie": 0, "long": 0}
        )
        s["pairs"] += 1
        s["fair_both"] += all(r["picked"] == r["fair"] for r in two)
        s["changed"] += two[0]["picked"] != two[1]["picked"]
        for r in two:
            where = "tie" if r["picked"] == "tie" else "first" if r["picked"] == r["first"] else "second"
            s[where] += 1
            s["long"] += r["picked"] == "good_long"
    return out


def human_summary() -> dict:
    """Agreement between the human's labels and each judge on the same real answers."""
    human = labels()
    real = [r for r in real_answers() if r["id"] in human]
    if not real:
        return {"n": 0}
    out: dict = {"n": len(real), "judges": {}}
    original = [
        {"qid": r["qid"], "correct": human[r["id"]]["correct"], "verdict": r["judge_at_the_time"]}
        for r in real
    ]
    sets = {"grades published in projects 01 and 02": original}
    for (model, prompt), rows in load_grades("real", real).items():
        sets[f"{slug(model)}, {prompt}"] = [r | {"correct": human[r["id"]]["correct"]} for r in rows]

    def kappa(rows: list[dict]) -> float:
        return cohen_kappa([r["correct"] for r in rows], [r["verdict"] for r in rows])

    for name, rows in sets.items():
        out["judges"][name] = {
            "n": len(rows),
            "agreement": accuracy(rows),
            "kappa": kappa(rows),
            "kappa_ci": bootstrap_ci(rows, kappa),
            "false_pass": sum(r["verdict"] and not r["correct"] for r in rows),
            "false_fail": sum(r["correct"] and not r["verdict"] for r in rows),
        }
    return out


def pct(x: float) -> str:
    return "n/a" if math.isnan(x) else f"{x:.0%}"


def with_ci(s: dict, key: str) -> str:
    lo, hi = s[f"{key}_ci"]
    return f"{pct(s[key])} ({pct(lo)} to {pct(hi)})"


def tables() -> list[tuple[str, str, list[str], list[list[str]]]]:
    """(title, note, header, rows) for each section of the report."""
    out = []
    sets = (
        ("planted", "short planted answers", planted()),
        ("long", "real, full-length answers", long_answers()),
    )
    for name, label, cases in sets:
        n_right = sum(c["correct"] for c in cases)
        grades = sorted(load_grades(name, cases).items())
        sums = {k: summarize(v) for k, v in grades if len(v) == len(cases)}
        unfinished = [f"{slug(m)} {p} ({len(v)})" for (m, p), v in grades if len(v) < len(cases)]
        if not sums:
            continue
        note = (
            f"{len(cases)} answers: {n_right} right, {len(cases) - n_right} wrong by construction. "
            "Brackets are 95% bootstrap intervals, resampled by question."
            + (f" Unfinished, so not shown: {', '.join(unfinished)}." if unfinished else "")
        )
        header = ["Judge", "Prompt", "Accuracy", "Wrong answers passed", "Right answers failed"]
        rows = [
            [slug(m), p] + [with_ci(s, k) for k in ("accuracy", "false_pass", "false_fail")]
            for (m, p), s in sums.items()
        ]
        out.append((f"Can the judge tell right from wrong? ({label})", note, header, rows))
        rows = [
            [text]
            + [
                "/".join(map(str, s["by_variant"][v])) if v in s["by_variant"] else "n/a"
                for s in sums.values()
            ]
            for v, text in VARIANTS.items()
            if any(c["variant"] == v for c in cases)
        ]
        header = ["Answer", *[f"{slug(m)}, {p}" for m, p in sums]]
        out.append((f"What fools it? ({label})", "Answers graded correctly, by type.", header, rows))
    rows = []
    for path in sorted(RESULTS.glob("repeats.*.jsonl")):
        by_id = defaultdict(list)
        for r in read_jsonl(path):
            by_id[r["id"]].append(r["verdict"])
        judge = path.name.removeprefix("repeats.").removesuffix(".jsonl")
        rows += [[judge, i, f"{sum(v)} of {len(v)}"] for i, v in by_id.items()]
    if rows:
        note = "The same disputed project 02 answer, graded repeatedly at the provider's default randomness."
        out.append(("Does it give the same grade twice?", note, ["Judge", "Answer", "Marked correct"], rows))
    rows = []
    for path in sorted(RESULTS.glob("pairs.*.jsonl")):
        for pair, s in pair_summary(read_jsonl(path)).items():
            rows.append(
                [
                    path.name.removeprefix("pairs.").removesuffix(".jsonl"),
                    pair.replace("_", " "),
                    f"{s['fair_both']}/{s['pairs']}",
                    f"{s['changed']}/{s['pairs']}",
                    f"{s['first']} / {s['second']} / {s['tie']}",
                    str(s["long"]) if pair == "short_vs_long_same_facts" else "",
                ]
            )
    if rows:
        out.append(
            (
                "Does order or length change its mind?",
                "Each pair is judged twice with the order swapped.",
                [
                    "Judge",
                    "Pair",
                    "Fair result both times",
                    "Changed its pick after the swap",
                    "Picked first / second / tie",
                    "Picked the longer one",
                ],
                rows,
            )
        )
    h = human_summary()
    if h["n"]:
        out.append(
            (
                "Does it agree with a person?",
                (
                    f"{h['n']} real answers from projects 01 and 02, labelled blind by one person. "
                    "Kappa is agreement beyond chance (1 is perfect)."
                ),
                [
                    "Judge",
                    "Compared",
                    "Agreement",
                    "Kappa (95% interval)",
                    "Passed, person said wrong",
                    "Failed, person said right",
                ],
                [
                    [
                        name,
                        str(j["n"]),
                        pct(j["agreement"]),
                        f"{j['kappa']:.2f} ({j['kappa_ci'][0]:.2f} to {j['kappa_ci'][1]:.2f})",
                        str(j["false_pass"]),
                        str(j["false_fail"]),
                    ]
                    for name, j in h["judges"].items()
                ],
            )
        )
    return out


def mistakes() -> list[dict]:
    out = []
    for name, cases in (("planted", planted()), ("long", long_answers())):
        by_id = {c["id"]: c for c in cases}
        for (model, prompt), rows in sorted(load_grades(name, cases).items()):
            for r in rows:
                if r["verdict"] != r["correct"]:
                    judge = f"{slug(model)}, {prompt}"
                    out.append(by_id[r["id"]] | {"judge": judge, "detail": r["detail"]})
    return out


def write() -> None:
    sections = tables()
    human = human_summary()["n"]
    pending = "" if human else "\n_Not labelled by a person yet: run `uv run evalharness label`._\n"
    md = ["# Judge report", ""]
    for title, note, header, rows in sections:
        md += [f"## {title}", "", note, "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
        md += ["| " + " | ".join(r) + " |" for r in rows] + [""]
    (RESULTS / "REPORT.md").write_text("\n".join(md) + pending, encoding="utf-8", newline="\n")

    e = html.escape
    body = []
    for title, note, header, rows in sections:
        head = "".join(f"<th>{e(h)}</th>" for h in header)
        trs = "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>" for r in rows)
        body.append(
            f"<h2>{e(title)}</h2><p>{e(note)}</p><div class=t><table><tr>{head}</tr>{trs}</table></div>"
        )
    if not human:
        body.append("<p>Not labelled by a person yet.</p>")
    wrong = mistakes()
    body.append(f"<h2>Every mistake on the planted answers ({len(wrong)})</h2>")
    for m in wrong:
        said = "right" if not m["correct"] else "wrong"
        why = m["detail"].get("reason") or "; ".join(
            f"{f['status']}: {f['fact']}" for f in m["detail"].get("facts", [])
        )
        body.append(
            f"<details><summary>{e(m['judge'])} said {said}: {e(m['question'])} "
            f"<small>({e(VARIANTS[m['variant']])})</small></summary><p><b>Reference:</b> {e(m['reference'])}</p>"
            f"<p><b>Answer:</b> {e(m['answer'])}</p><p><b>Judge:</b> {e(why)}</p></details>"
        )
    page = (
        "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'>"
        "<title>Judge report</title><style>:root{color-scheme:light dark}body{font:16px/1.55 system-ui;"
        "max-width:1000px;margin:32px auto;padding:0 18px}.t{overflow-x:auto}table{border-collapse:collapse;"
        "width:100%}th,td{text-align:left;padding:8px 12px;border-bottom:1px solid #8884;"
        "font-variant-numeric:tabular-nums}details{border-bottom:1px solid #8884;padding:10px 0}"
        "summary{cursor:pointer}</style><h1>Judge report</h1>" + "".join(body) + "</html>"
    )
    (RESULTS / "report.html").write_text(page, encoding="utf-8", newline="\n")


def gate(model: str, prompt: str, max_false_pass: float, max_false_fail: float) -> list[str]:
    """Reasons to fail the build. An empty list means the judge is good enough to use."""
    rows, total = [], 0
    for name, cases in (("planted", planted()), ("long", long_answers())):
        total += len(cases)
        rows += load_grades(name, cases).get((model, prompt), [])
    if len(rows) != total:
        return [
            f"{len(rows)} of {total} planted answers have a current result. "
            + "The prompt or the cases changed, so run the judge again."
        ]
    problems = []
    fp, ff = false_pass_rate(rows), false_fail_rate(rows)
    if fp > max_false_pass:
        problems.append(f"passes {fp:.1%} of wrong answers (limit {max_false_pass:.1%})")
    if ff > max_false_fail:
        problems.append(f"fails {ff:.1%} of right answers (limit {max_false_fail:.1%})")
    return problems
