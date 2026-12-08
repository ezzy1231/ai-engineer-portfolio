# 02 · Agentic RAG with LangGraph for Corvane Payments

**An agent that decides where to look (docs, internal database, or the web), retries bad searches,
splits multi-part questions into parallel sub-searches, and checks its own answer before replying.**
It builds on the retrieval pipeline from [project 01](../01-advanced-rag).

> Corvane Payments is a fictional company created for this portfolio. The agent works over its
> [knowledge base](../../company/corvane/README.md) and a synthetic internal SQLite database of plans,
> merchants, payouts and incidents.

## Why an agent?

Single-pass RAG (retrieve once, answer once) fails on questions like these:

| Question | What it needs |
|---|---|
| *"Why did Peakline Fitness's most recent payout fail, and what do they need to do?"* | A **database** lookup (the payout failed with `account_closed`) **plus** the payouts policy doc |
| *"For US card payments: how long until a refund reaches the customer, how many days to answer a dispute, and how long does a payout take?"* | Three separate searches across three documents |
| *"my hook thing keeps saying the sig is wrong??"* | A **rewritten** query in documentation vocabulary |
| *"What does ACH return code R02 mean?"* | General industry knowledge, not Corvane docs: **web search**, clearly labeled |
| *"Write me a poem about the ocean."* | A polite refusal, not a retrieval call |

## The graph

```mermaid
graph TD;
    START([start]) --> route
    route -.docs.-> retrieve
    route -.database.-> sql
    route -.web.-> web
    route -.decompose.-> decompose
    route -.refuse.-> refuse
    sql --> retrieve
    retrieve --> grade
    grade -.relevant.-> generate
    grade -.nothing relevant.-> rewrite
    grade -.still nothing after 2 rewrites.-> give_up
    rewrite --> retrieve
    decompose -.Send × N in parallel.-> research
    research --> generate
    web --> generate
    generate --> check_grounded
    check_grounded -.unsupported claims, 1 retry.-> generate
    check_grounded -.grounded.-> END([end])
    give_up --> END
    refuse --> END
```

| Node | What it does | Model |
|---|---|---|
| `route` | Structured-output classifier: `docs`, `database`, `web`, `decompose`, `refuse` | Claude Haiku 5.5 |
| `retrieve` | Project 01's production pipeline (hybrid search + reranker, audience filter) | local models |
| `grade` | **Corrective RAG**: keeps only sources that actually help answer | Claude Haiku 5.5 |
| `rewrite` | Rewrites the query in docs vocabulary (max 2 times, then gives up honestly) | Claude Haiku 5.5 |
| `sql` | Text-to-SQL over the internal DB: one `SELECT` only, read-only SQLite connection, keyword blocklist, 50-row cap, one self-repair retry on errors | Claude Opus 5.5 |
| `web` | Anthropic server-side web search, only for general industry questions, labeled as "not Corvane policy" | Claude Opus 5.5 |
| `decompose` + `research` | Splits the question and researches sub-questions **in parallel** with LangGraph `Send` | Claude Haiku 5.5 |
| `generate` | Cited answer from docs, database rows and web results | Claude Opus 5.5 |
| `check_grounded` | **Self-RAG** style check that every claim is supported; regenerates once with the unsupported claims as feedback | Claude Haiku 5.5 |

## Safety decisions

- **Internal data never reaches public users.** The `database` route is rewritten to `docs` in public
  mode, and document retrieval filters out internal docs. Both rules are enforced in code, and both are
  covered by tests.
- **The web is never used for Corvane facts.** Mixing a company's answers with whatever the internet says
  about "Corvane" would be a hallucination risk, so web search is a separate route for general knowledge only.
- **SQL is defense in depth**: validation, a read-only connection, no multi-statements, row caps.
- **Loops are bounded**: 2 rewrites, 2 generations, LangGraph recursion limit 25.

## Evaluation

`agentic-rag eval` runs every question through **both** systems (project 01's single-pass pipeline and
this agent) and grades them with the same LLM judge:

- 18 agentic questions ([`evals/build_golden.py`](evals/build_golden.py)): database, decompose, web,
  refuse and vague-query cases, each labeled with the route the agent should take
- plus the full 91-question set from project 01, to check that the agent doesn't do **worse** on simple
  questions

Reported per system: correctness (overall and per question type), faithfulness, routing accuracy,
p50/p95 latency, average steps and **cost per question**. The point is the trade-off: how much accuracy
the extra steps buy, and what they cost in time and money.

<!-- RESULTS:START -->
_Run `uv run agentic-rag eval` with an `ANTHROPIC_API_KEY` to fill in this section._
<!-- RESULTS:END -->

The control flow is also unit-tested with a fake LLM ([`tests/test_graph.py`](tests/test_graph.py)):
the rewrite loop gives up after 2 tries, database access is blocked in public mode, decomposition fans
out, ungrounded answers are regenerated, and destructive SQL is rejected.

## Run it

```bash
cd projects/02-agentic-rag
uv sync
cp ../../.env.example ../../.env   # add ANTHROPIC_API_KEY, or OPENROUTER_API_KEY for free models

uv run agentic-rag ask "Why did Peakline Fitness's most recent payout fail?" --audience internal
uv run agentic-rag ask "For US card payments: refund timing, dispute deadline and payout timing?"
uv run agentic-rag graph          # print the graph as Mermaid
uv run agentic-rag eval           # agent vs single-pass, LLM-judged
uv run agentic-rag serve          # UI with live agent steps at http://127.0.0.1:8001
uv run --group dev pytest         # control-flow tests, no API key
```

## Limitations and next steps

- The router is one LLM call. Routing mistakes cost the most, so the next step is a router eval with
  more borderline questions and a confusion matrix.
- Conversation memory isn't implemented: each question is independent. A LangGraph checkpointer would
  add multi-turn follow-ups.
- Text-to-SQL is safe but not always right. A semantic layer (pre-defined, tested queries such as
  "payouts for merchant X") would be more reliable for production support use.
