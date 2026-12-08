# 01 · Advanced RAG for Corvane Payments

**[Live demo](https://corvane-rag.vercel.app)** · try *"What is the live mode rate limit?"*, or switch to
Internal support and ask *"What caused the March 12 webhook delays?"*

**A documentation assistant for a payments API company that answers with citations, refuses when it
doesn't know, never shows internal documents to the public, and has a measured retrieval pipeline.**

> Corvane Payments is a fictional company created for this portfolio. Its
> [29-document knowledge base](../../company/corvane/README.md) (API reference, pricing, SLA, security,
> KYC, internal runbooks, incident postmortems) was written to be realistic and to include real-world
> retrieval traps.

```mermaid
flowchart LR
    Q[Question + mode<br/>public / internal] --> T{Query transform<br/>none · HyDE · multi-query}
    T --> D[Dense search<br/>bge-small → Qdrant<br/>audience filter]
    T --> K[Keyword search<br/>BM25]
    D --> F[Reciprocal rank fusion]
    K --> F
    F --> R[Cross-encoder reranker<br/>bge-reranker-base]
    R --> G{Best relevance<br/>≥ threshold?}
    G -- no --> N["I couldn't find this in the docs"<br/>no LLM call]
    G -- yes --> L[Claude Opus 5.5<br/>numbered sources → cited answer]
    L --> U[Streaming UI<br/>clickable citations]
    subgraph Ingestion
        C[29 Markdown docs] --> CH[Heading-aware chunks<br/>+ optional LLM context]
        CH --> D
        CH --> K
    end
```

## The problem

Corvane's support team answers the same developer questions every day: *"How do I verify webhook
signatures?"*, *"What's the rate limit?"*, *"Why hasn't my first payout arrived?"*. The answers are in
the docs, but spread across 29 pages. A first prototype built with "embed chunks, take the top 3" gave
confident wrong answers. For example, it quoted the **old** rate limit (50 requests/second) from the
changelog instead of the current one (100).

## What I built

| Layer | Choice | Why |
|---|---|---|
| Chunking | Heading-aware Markdown chunks with a `Doc > Section` breadcrumb (plus fixed-size and parent-child variants for comparison) | Tables and code blocks stay intact; every chunk says where it comes from |
| Dense retrieval | `bge-small-en-v1.5` embeddings in **Qdrant** (local mode), with an `audience` payload filter | A real vector DB with metadata filtering; runs without a server |
| Keyword retrieval | **BM25** with a tokenizer that keeps API identifiers (`cvn_live_`, `Corvane-Signature`) | Exact terms like error codes and header names are where embeddings are weakest |
| Fusion | **Reciprocal rank fusion** (k = 60) | No score calibration needed between the two retrievers |
| Reranking | `bge-reranker-base` **cross-encoder** on the top 30 | Reads the query and chunk together; also gives a usable relevance probability |
| Query transforms | **HyDE** and **multi-query** rewriting (Claude Haiku 5.5) | Evaluated, not assumed: see the ablation |
| Contextual retrieval | Claude writes a 1–2 sentence context for every chunk before indexing (cached) | Fixes chunks that make no sense without their document |
| "I don't know" gate | If the best reranker probability is below a threshold, skip the LLM and say so | Cheaper, and the model can't hallucinate an answer to a question the docs don't cover |
| Access control | Public mode filters out `audience: internal` docs **at retrieval time** | The model can't leak what it never sees |
| Generation | Claude Opus 5.5 (effort `low`), numbered `<source>` blocks, inline `[n]` citations, streaming | Sources are marked as data, not instructions (prompt-injection hygiene) |
| Serving | FastAPI + Server-Sent Events + a chat UI with a clickable source panel | |

## Results

### Retrieval ablation (78 answerable questions, document-level metrics)

Each row adds one technique. Computed by `advrag eval-retrieval`; raw numbers in
[`evals/results/`](evals/results/).

<!-- ABLATION:START -->
| Pipeline | Recall@5 | MRR | nDCG@5 | Hit@1 | Multi-hop recall | Trap recall | p50 latency |
|---|---|---|---|---|---|---|---|
| 1 Fixed chunks + dense | 0.955 | 0.890 | 0.900 | 0.821 | 0.792 | 1.000 | 19 ms |
| 2 Markdown chunks + dense | 0.968 | 0.927 | 0.929 | 0.872 | 0.875 | 1.000 | 21 ms |
| 3 Markdown chunks + BM25 | 0.962 | 0.894 | 0.893 | 0.821 | 0.833 | 1.000 | 0 ms |
| 4 Hybrid (dense + BM25, RRF) | 0.981 | 0.918 | 0.927 | 0.859 | 0.875 | 1.000 | 22 ms |
| 5 Hybrid + reranker | 0.994 | 0.948 | 0.953 | 0.910 | 0.958 | 1.000 | 3712 ms |
| 6 Parent-child + hybrid + reranker | 0.994 | 0.948 | 0.953 | 0.910 | 0.958 | 1.000 | 3368 ms |
| 7 HyDE (dense) + reranker | _not run yet (LLM calls)_ | | | | | | |
| 8 Multi-query hybrid + reranker | _not run yet (LLM calls)_ | | | | | | |
| 9 Contextual chunks + hybrid + reranker | _not run yet (LLM calls)_ | | | | | | |

Latency is measured on a laptop CPU (no GPU). The reranker dominates it, so a GPU or a smaller
cross-encoder would bring it down. Rows 7–9 call Claude during retrieval and run when an API key is set.

**What the numbers say**

- **Structure-aware chunking beats fixed windows** (nDCG@5 0.900 → 0.929). Breadcrumbs like
  `Webhooks > Verify signatures` give each chunk the context it would otherwise lose.
- **Neither retriever wins alone.** Dense search misses exact identifiers; BM25 misses paraphrases.
  Fusing them gives the best recall before reranking (0.981).
- **The cross-encoder reranker is the biggest single gain**: Hit@1 0.859 → 0.910 and multi-hop recall
  0.875 → 0.958. It is also the biggest latency cost, which is the trade-off to discuss with a customer.
- **Parent-child chunking added nothing here.** Corvane's sections are short, so a "parent" is almost
  the same as a chunk. It is worth it for long sections, not by default.
- **Zero leaks:** across all 91 questions in public mode, no internal document was ever retrieved.
- **The reranker score is not a reliable "I don't know" signal** (AUROC 0.80). *"How do I install
  the Corvane app on Shopify?"* scores 0.98 because it matches pages about apps and installs, while some
  real questions score 0.01. So the pre-LLM gate is set low (0.01) and only blocks clearly off-topic
  questions. The real refusal decision is made by the grounded prompt and measured in the answer eval
  below. Retrieval similarity alone can't do that safely.

Production pipeline: **markdown chunks + hybrid search + reranker** (row 5).
<!-- ABLATION:END -->

### Cloud deployment pipeline

The [live demo](https://corvane-rag.vercel.app) runs on Vercel, where a serverless function must stay
under 500 MB, so PyTorch (~1 GB) and the 1.1 GB bge reranker don't fit. The deployed pipeline keeps the
same design with lighter parts: the same bge-small embeddings as a quantized ONNX model, vectors
precomputed at build time and searched with NumPy, and a smaller cross-encoder (MiniLM-L6, 80 MB).
Same eval set, same code:

| Pipeline | Recall@5 | MRR | nDCG@5 | Hit@1 | Multi-hop recall | p50 latency |
|---|---|---|---|---|---|---|
| 5 Local: PyTorch, Qdrant, bge-reranker-base | 0.994 | 0.948 | 0.953 | 0.910 | 0.958 | 3.3 s |
| Cloud: ONNX, NumPy, MiniLM-L6 reranker | 0.994 | **0.966** | **0.969** | **0.936** | 0.958 | **1.0 s** |

The smaller reranker is **no worse and 3× faster** here: Corvane's sections are short, so the larger
model's extra capacity doesn't pay off. Public mode still leaked zero internal documents. I'd re-check
this on a bigger corpus before choosing the small model by default.

### The eval set

[`evals/golden.jsonl`](evals/golden.jsonl) has **91 hand-written questions** with gold documents and
reference answers (source: [`evals/build_golden.py`](evals/build_golden.py)):

| Type | # | What it tests |
|---|---|---|
| factual | 49 | One fact from one document |
| trap | 7 | Superseded values (old rate limit, old instant payout maximum) and confusable numbers (7-day capture vs 9-day dispute window) |
| multi_hop | 12 | Needs two documents, e.g. *"On Standard, how much do I lose if I refund a $100 card payment?"* (pricing + refunds) |
| internal | 10 | Support-copilot mode: runbooks, escalation policy, postmortems |
| leakage | 3 | Internal-only questions asked in **public** mode; must not leak |
| unanswerable | 10 | Not in the docs (Apple Pay, GraphQL, SEPA pricing); must say "I don't know" |

### End-to-end answer quality

`advrag eval-answers` runs every question through the full pipeline and grades it with an LLM judge
(Claude Sonnet 5.5, structured output): correctness against the reference, faithfulness to the sources,
refusal on unanswerable questions, and leakage. Results are written to `evals/results/answer_eval.json`.

<!-- ANSWERS:START -->
Run on free models: answers by **gpt-oss-120b** (Groq), graded by **Qwen 3.8 27B** (Groq), a different
model family from the one it grades. 90 of 91 questions finished; one hit the free tier's daily token
cap. Raw rows and judge reasons: [`evals/results/answer_eval.json`](evals/results/answer_eval.json).

| Metric | Result |
|---|---|
| Correct, answerable questions (factual, trap, multi-hop, internal) | **87%** |
| ↳ factual · trap · multi-hop · internal | 94% · 86% · 73% · 70% |
| Faithful to the cited sources | **97%** |
| Refused when the docs don't have the answer (10 questions) | **100%** |
| Wrongly refused an answerable question | 1% (1 of 77) |
| Internal information leaked in public mode | **0%** |
| Latency p50 / p95 (laptop CPU retrieval + Groq) | 3.2 s / 5.4 s |
| LLM cost | $0 (free tiers) |

**What the misses show**

- **Multi-hop and internal questions are the weak spot** (73% and 70%). Most misses aren't wrong
  facts but *incomplete* ones: the SEV1 answer gave the 15-minute response time but left out the
  30-minute update cadence; the risk-review answer dropped the "more than 5 business days" condition.
  The judge counts a missing condition as wrong, which is the right standard for a support tool.
- **Traps mostly work:** 6 of 7 superseded or confusable values were answered with the current value.
  The miss gave the $10,000 per-payout maximum but not the $50,000 daily limit.
- **Refusal works without hurting recall:** every unanswerable question was refused, and only one
  answerable question was (a prohibited-business question whose answer is implied, not stated).
- Multi-hop questions are the motivation for [project 02](../02-agentic-rag).
<!-- ANSWERS:END -->

## Run it

```bash
cd projects/01-advanced-rag
uv sync                                   # Python 3.12, CPU PyTorch
cp ../../.env.example ../../.env         # add ANTHROPIC_API_KEY, or a free GROQ_API_KEY
                                          # (only needed for answers and LLM-based retrieval variants)

uv run advrag search "how do I verify webhook signatures"   # retrieval only, no API key
uv run advrag ask "What is the live mode rate limit?"
uv run advrag ask "What caused the March 12 webhook delays?" --audience internal
uv run advrag eval-retrieval      # ablation table (LLM rows run if a key is set)
uv run advrag eval-answers        # LLM-judged end-to-end eval
uv run advrag serve               # chat UI at http://127.0.0.1:8000
uv run --group dev pytest         # unit tests
```

## Project layout

```
src/advrag/
  corpus.py      load Markdown + front matter
  chunking.py    fixed | markdown | parent_child
  retriever.py   Qdrant + BM25 + RRF + HyDE/multi-query + contextual retrieval + reranker
  generate.py    citations, refusal gate, streaming
  llm.py         Claude, or free models on Groq / Gemini / OpenRouter: structured outputs, cost ledger
  evaluate.py    retrieval ablations, leakage check, refusal calibration, LLM-judged answers
  api.py         FastAPI + SSE
static/index.html  chat UI
evals/           golden set + results
```

## Design decisions and trade-offs

- **Document-level gold labels**, not chunk-level. They stay valid when chunking changes, which is what
  lets one eval set compare three chunking strategies.
- **The access filter lives in the retriever, not the prompt.** "Don't reveal internal docs" in a system
  prompt is a request; a payload filter is a guarantee.
- **The refusal gate is deliberately weak.** I expected the reranker probability to separate answerable
  from unanswerable questions; the eval showed it doesn't (AUROC 0.80, heavy overlap). It now catches only
  clearly off-topic questions, and "I don't know" is the prompt's job, checked by the LLM judge.
- **Local embeddings and reranker** keep retrieval free and private; only generation calls an API.
- **One LLM interface, several providers.** Claude (Opus 5.5 answers, Sonnet 5.5 judge) is the default.
  With a free Groq key instead, answers run on `gpt-oss-120b` and the eval judge on `qwen3.8-27b`, so
  the judge is a different model family from the one it grades. (Gemini is supported too, but its free
  tier allows about 20 requests a day per model, too few for a full eval.) Every model id names its
  provider (`groq:openai/gpt-oss-120b`), so each role can be switched in `.env` without code changes.

## Limitations and next steps

- 29 documents is small. At 10k+ documents I'd add metadata pre-filters (product area, API version),
  ANN index tuning, and incremental re-indexing on doc changes.
- Gold labels were written by one person; a second annotator would let me measure label agreement.
- Freshness is handled in the prompt ("prefer the most recent source"); a production system should mark
  superseded passages at ingestion time.
- Multi-hop questions are where single-pass retrieval struggles. That's what
  [project 02](../02-agentic-rag) addresses.
