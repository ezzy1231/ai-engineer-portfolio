"""Graph tests with fake LLM and retriever: checks routing and control flow without an API key."""

import pytest

from agentic_rag import graph, tools
from agentic_rag.graph import Grades, GroundCheck, RouteDecision, SubQuestions


class FakeSource:
    def __init__(self, doc_id):
        self.n, self.doc_id, self.title, self.section = 1, doc_id, doc_id.title(), ""
        self.path, self.audience, self.relevance, self.text = (
            f"/docs/{doc_id}",
            "public",
            0.9,
            f"text of {doc_id}",
        )


@pytest.fixture
def fake(monkeypatch):
    calls = {"route": "docs", "relevant": [[1]], "grounded": [True]}

    def parse(prompt, fmt, **kw):
        if fmt is RouteDecision:
            return RouteDecision(route=calls["route"], reason="test")
        if fmt is Grades:
            return Grades(relevant=calls["relevant"].pop(0) if calls["relevant"] else [1])
        if fmt is SubQuestions:
            return SubQuestions(questions=["sub one?", "sub two?"])
        if fmt is GroundCheck:
            ok = calls["grounded"].pop(0) if calls["grounded"] else True
            return GroundCheck(grounded=ok, unsupported_claims=[] if ok else ["made up"])
        raise AssertionError(fmt)

    monkeypatch.setattr(graph.llm, "parse", parse)
    monkeypatch.setattr(
        graph.llm, "complete", lambda prompt, **kw: "rewritten query" if "Rewrite" in prompt else "answer [1]"
    )
    monkeypatch.setattr(graph, "retrieve", lambda q, cfg, aud: ["hit"])
    monkeypatch.setattr(graph, "build_sources", lambda hits: [FakeSource("webhooks")])
    monkeypatch.setattr(tools, "text_to_sql", lambda q: {"sql": "SELECT 1", "columns": ["x"], "rows": [(1,)]})
    return calls


def steps(out):
    return [s["step"] for s in out["trace"]]


def test_docs_route(fake):
    out = graph.run("How do I verify webhooks?")
    assert steps(out) == ["route", "retrieve", "grade", "generate", "check_grounded"]
    assert out["answer"] == "answer [1]"


def test_corrective_rag_rewrites_then_gives_up(fake):
    fake["relevant"] = [[], [], []]
    out = graph.run("vague question")
    assert steps(out).count("rewrite") == graph.MAX_REWRITES
    assert steps(out)[-1] == "give_up"


def test_rewrite_then_success(fake):
    fake["relevant"] = [[], [1]]
    out = graph.run("vague question")
    assert "rewrite" in steps(out) and out["answer"] == "answer [1]"


def test_database_route_blocked_in_public_mode(fake):
    fake["route"] = "database"
    assert "sql" not in steps(graph.run("why is my payout late?", "public"))
    assert "sql" in steps(graph.run("why is Peakline's payout late?", "internal"))


def test_decompose_fans_out(fake):
    fake["route"] = "decompose"
    assert steps(graph.run("three things?")).count("research") == 2


def test_regenerates_when_not_grounded(fake):
    fake["grounded"] = [False, True]
    assert steps(graph.run("q?")).count("generate") == 2


def test_refuse(fake):
    fake["route"] = "refuse"
    assert steps(graph.run("write a poem")) == ["route", "refuse"]


def test_sql_guard():
    for bad in ["DELETE FROM merchants", "SELECT 1; DROP TABLE plans", "ATTACH 'x' AS y"]:
        with pytest.raises(ValueError):
            tools.validate_sql(bad)
    assert tools.run_sql("SELECT COUNT(*) FROM incidents WHERE severity='SEV1'")["rows"] == [(2,)]
