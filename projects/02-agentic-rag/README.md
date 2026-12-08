# 02 · Agentic RAG with LangGraph

**Customer story:** "Simple RAG can't handle questions that need several lookups, or questions our docs don't cover."

## What to build (as a LangGraph state machine)
- **Router**: send the query to vector search, SQL over a product DB, or web search
- **Corrective RAG (CRAG)**: grade retrieved docs → if they're poor, rewrite the query and retry, or fall back to web search
- **Self-RAG checks**: grade the answer for groundedness → regenerate if the answer is unsupported
- **Query decomposition** for multi-hop questions; parallel sub-queries
- Loop limits, state checkpointing, and full traces (LangSmith or Langfuse)

## Evaluation
- Same golden set as project 01 plus 25 multi-hop questions
- Compare with project 01's best pipeline: accuracy vs extra latency and tokens; average number of loops per question

## Skills shown
LangGraph, routing, self-correction, tool use, tracing, trade-off analysis
