"""Fast unit tests: no models, no API key."""

from advrag.chunking import chunk
from advrag.config import SETTINGS
from advrag.corpus import load_corpus, parse_markdown
from advrag.evaluate import load_golden, score_ranking
from advrag.generate import Source, build_prompt, should_refuse
from advrag.retriever import Hit, rrf, tokenize

DOCS = load_corpus(SETTINGS.corpus_dir)


def test_corpus_loads_with_unique_ids_and_audiences():
    assert len(DOCS) >= 25
    assert {d.audience for d in DOCS} == {"public", "internal"}


def test_front_matter_parsing():
    d = parse_markdown("---\nid: x\ntitle: X\naudience: internal\n---\n# Hello\nbody", "fallback")
    assert (d.id, d.title, d.audience) == ("x", "X", "internal")
    assert d.text.startswith("# Hello")


def test_markdown_chunks_carry_breadcrumbs_and_audience():
    chunks = chunk(DOCS, "markdown")
    webhook = [c for c in chunks if c.doc_id == "webhooks" and c.section == "Verify signatures"]
    assert webhook and webhook[0].text.startswith("Webhooks > Verify signatures")
    assert all(c.audience in ("public", "internal") for c in chunks)


def test_parent_child_returns_parent_section():
    chunks = chunk(DOCS, "parent_child")
    c = next(c for c in chunks if c.doc_id == "refunds-api")
    assert len(c.context_text) >= len(c.text) - len(c.title) - 10


def test_rrf_rewards_agreement():
    fused = dict(rrf([["a", "b", "c"], ["b", "a", "d"]]))
    assert fused["a"] == fused["b"] > fused["c"]


def test_tokenizer_keeps_api_identifiers():
    toks = tokenize("Use cvn_live_ keys and Corvane-Signature on /v2/payments")
    assert "cvn_live_" in toks and "corvane-signature" in toks


def test_score_ranking_any_and_all():
    assert score_ranking(["x", "a"], ["a"], "any")["mrr"] == 0.5
    s = score_ranking(["a", "x", "b"], ["a", "b"], "all")
    assert s["recall@5"] == 1.0 and 0 < s["ndcg@5"] < 1


def test_golden_set_is_valid():
    ids = {d.id for d in DOCS}
    golden = load_golden()
    assert len(golden) >= 80
    for g in golden:
        assert set(g["gold_docs"]) <= ids, g["id"]
        if g["type"] in {"factual", "trap", "multi_hop", "internal"}:
            assert g["gold_docs"], g["id"]


def test_refusal_gate():
    assert should_refuse([])
    c = chunk(DOCS, "markdown")[0]
    assert should_refuse([Hit(c, 0.1, relevance=0.001)])
    assert not should_refuse([Hit(c, 0.1, relevance=0.9)])


def test_prompt_wraps_sources():
    p = build_prompt("q?", [Source(1, "d", "T", "S", "/p", "public", 0.9, "body")])
    assert '<source id="1" title="T" path="/p">' in p and p.endswith("Question: q?")


def test_native_citations_are_normalized():
    from advrag.llm import _fix_citations

    assert _fix_citations("fee is 2.7% 【4†L1-L4】 and 【12†source】.") == "fee is 2.7% [4] and [12]."
    assert _fix_citations("raised to 100 【2】.") == "raised to 100 [2]."


def test_fallback_chain_skips_providers_without_keys(monkeypatch):
    from advrag import llm

    monkeypatch.setenv("FALLBACK_MODELS", "groq:b, gemini:c, groq:a")
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert llm._fallback_chain("groq:a") == ["groq:a", "groq:b"]
    monkeypatch.delenv("FALLBACK_MODELS")
    assert llm._fallback_chain("groq:a") == ["groq:a"]
