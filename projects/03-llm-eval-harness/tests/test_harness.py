import importlib.util
import json
import math
import threading
import urllib.error
import urllib.request
from collections import Counter

import pytest

from evalharness import client, judges, label, report, runs, stats


def test_kappa_known_value():
    a = [True] * 25 + [False] * 25
    b = [True] * 20 + [False] * 5 + [True] * 10 + [False] * 15
    assert stats.cohen_kappa(a, b) == pytest.approx(0.4)
    assert stats.cohen_kappa(a, a) == 1
    assert math.isnan(stats.cohen_kappa([True] * 5, [True] * 5))  # undefined with only one grade in use


def test_error_rates_and_interval():
    rows = [{"qid": str(i), "correct": i % 2 == 0, "verdict": i % 2 == 0 or i < 4} for i in range(20)]
    assert stats.false_pass_rate(rows) == pytest.approx(0.2)
    assert stats.false_fail_rate(rows) == 0
    lo, hi = stats.bootstrap_ci(rows, stats.accuracy, n=500)
    assert lo < stats.accuracy(rows) <= hi


def test_planted_set_is_sound():
    cases = runs.planted()
    assert len(cases) == len({c["id"] for c in cases}) == 96
    for qid in {c["qid"] for c in cases}:
        v = {c["variant"]: c for c in cases if c["qid"] == qid}
        assert len({c["answer"] for c in v.values()}) == len(v)
        if "good" in v:
            assert v["good"]["answer"] in v["good_long"]["answer"]
            assert [k for k in v if v[k]["correct"]] == ["good", "good_long"]


def test_long_set_matches_its_builder():
    path = runs.EVALS / "build_long.py"
    spec = importlib.util.spec_from_file_location("build_long", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    cases = runs.long_answers()
    assert cases == module.build()
    assert len(cases) == 48
    for qid in {c["qid"] for c in cases}:
        assert len({c["answer"] for c in cases if c["qid"] == qid}) == 4


def verdict(*statuses, declined=False):
    facts = [judges.Fact(fact="f", quote="", status=s) for s in statuses]
    return judges.ChecklistVerdict(facts=facts, declined=declined)


def test_checklist_rule():
    assert judges.checklist_decision(verdict("stated", "stated"), "factual")
    assert not judges.checklist_decision(verdict("stated", "missing"), "factual")
    assert not judges.checklist_decision(verdict("contradicted"), "factual")
    assert not judges.checklist_decision(verdict(), "factual")
    assert judges.checklist_decision(verdict("missing", declined=True), "unanswerable")
    assert not judges.checklist_decision(verdict("stated"), "unanswerable")


def test_only_free_models_allowed():
    assert client.split_model("openrouter:z-ai/glm-5.3:free") == ("openrouter", "z-ai/glm-5.3:free")
    for bad in ("openrouter:openai/gpt-5", "claude-opus-5-5", "groq:"):
        with pytest.raises(ValueError):
            client.split_model(bad)


def test_json_extraction():
    assert json.loads(client.first_json_object('ok ```json\n{"a": "} {"}\n``` done')) == {"a": "} {"}
    with pytest.raises(ValueError):
        client.first_json_object('{"a": ')


def test_resume_and_stale_results(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "RESULTS", tmp_path)
    monkeypatch.setattr(report, "RESULTS", tmp_path)
    monkeypatch.setattr(report, "long_answers", list)
    calls = Counter()

    def fake(case, prompt, model):
        calls["n"] += 1
        if case["id"] == "q007:good" and calls["n"] < 97:
            raise RuntimeError("rate limit")
        return {"verdict": case["correct"], "detail": {}}

    monkeypatch.setattr(judges, "grade", fake)
    model = "openrouter:x/y:free"
    runs.run_grades(runs.planted(), "planted", ["checklist"], model, 1)
    assert "95 of 96" in report.gate(model, "checklist", 0, 0)[0]
    runs.run_grades(runs.planted(), "planted", ["checklist"], model, 1)
    assert calls["n"] == 97  # only the failed one ran again
    assert report.gate(model, "checklist", 0, 0) == []
    monkeypatch.setitem(judges.PROMPTS, "checklist", ("edited prompt", judges.ChecklistVerdict))
    assert "run the judge again" in report.gate(model, "checklist", 0, 0)[0]


def test_gate_fails_a_lenient_judge(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "RESULTS", tmp_path)
    monkeypatch.setattr(report, "RESULTS", tmp_path)
    monkeypatch.setattr(judges, "grade", lambda c, p, m: {"verdict": True, "detail": {}})
    runs.run_grades(runs.planted(), "planted", ["holistic"], "groq:m", 2)
    assert "96 of 144" in report.gate("groq:m", "holistic", 1, 1)[0]
    runs.run_grades(runs.long_answers(), "long", ["holistic"], "groq:m", 2)
    assert "passes 100.0% of wrong answers" in report.gate("groq:m", "holistic", 0.05, 0.05)[0]


def test_pair_summary_spots_position_bias():
    rows = [
        {"pair": "short_vs_long_same_facts", "qid": "1", "first": f, "picked": f, "fair": "tie"}
        for f in ("good", "good_long")
    ]
    s = report.pair_summary(rows)["short_vs_long_same_facts"]
    assert (s["changed"], s["first"], s["fair_both"], s["long"]) == (1, 2, 0, 1)


def test_label_page_is_blind_and_saves(tmp_path, monkeypatch):
    monkeypatch.setattr(label, "LABELS", tmp_path / "labels.jsonl")
    server = label.make_server(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"

    def post(body):
        req = urllib.request.Request(
            f"{base}/label", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        return urllib.request.urlopen(req).status

    try:
        items = json.load(urllib.request.urlopen(f"{base}/items"))
        assert len(items) == 50
        assert set(items[0]) == {"id", "question", "reference", "answer", "decline", "label"}
        assert post({"id": items[0]["id"], "correct": False}) == 200
        with pytest.raises(urllib.error.HTTPError):
            post({"id": "nope", "correct": True})
        again = json.load(urllib.request.urlopen(f"{base}/items"))
        assert again[0]["label"] is False and again[1]["label"] is None
    finally:
        server.shutdown()


def test_requests_are_spaced_out(monkeypatch):
    waits = []
    monkeypatch.setattr(client, "_next_slot", {})
    monkeypatch.setattr(client.time, "monotonic", lambda: 100.0)
    monkeypatch.setattr(client.time, "sleep", waits.append)
    for _ in range(3):
        client.wait_turn("openrouter")
    assert waits == pytest.approx([0, 3.3, 6.6])


def test_daily_limit_stops_the_run(tmp_path):
    calls = []

    def limited():
        calls.append(1)
        raise RuntimeError("Rate limit reached on requests per day (RPD)")

    runs._run({str(i): limited for i in range(10)}, tmp_path / "x.jsonl", 1)
    assert len(calls) == 1


def test_repeats_use_default_randomness(tmp_path, monkeypatch):
    seen = []

    def fake(case, prompt, model, temperature=0):
        seen.append((case["id"], temperature))
        return {"verdict": True, "detail": {}}

    monkeypatch.setattr(runs, "RESULTS", tmp_path)
    monkeypatch.setattr(judges, "grade", fake)
    runs.run_repeats("groq:m", 3, 1)
    assert len(seen) == 3 * len(runs.DISPUTED)
    assert {t for _, t in seen} == {None}


def test_saved_judge_passes_the_gate():
    assert report.gate("cloudflare:@cf/qwen/qwen3.8-27b", "holistic", 0.05, 0.05) == []
