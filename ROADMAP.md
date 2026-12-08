# Roadmap

## Build order (about 12–14 weeks part-time)

| Phase | Projects | Why this order |
|---|---|---|
| 1 · Foundations (wk 1–3) | 03 Eval harness (v1) → 01 Advanced RAG | Build the eval tool first so every later project has numbers |
| 2 · Agents (wk 4–7) | 02 Agentic RAG → 06 Triage agent → 04 Agent evals → 05 Multi-agent | Each step adds one orchestration idea; 04 measures 05 and 06 |
| 3 · Safety (wk 8–9) | 08 Guardrails & red-team → 09 Safety eval suite | Attack your own agents from phase 2: the strongest story in the repo |
| 4 · Production (wk 10–12) | 11 LLMOps gateway → 07 MCP server | Put everything behind one gateway; publish a real package |
| 5 · Models (wk 13–14) | 10 Fine-tuning → 12 Multimodal extraction | Breadth: open models, vision, batch |

**Short on time? The 5 strongest projects:** 01 Advanced RAG, 03 Eval harness, 05 Multi-agent,
08 Guardrails & red-team, 11 LLMOps gateway. Together they cover RAG, evals, orchestration,
safety, and production.

## DataCamp course → project mapping
Fill this in with your course list, so every course becomes something you've built:

| Course topic | Use it in |
|---|---|
| OpenAI API / prompt engineering | 03, 06, 12 |
| Embeddings & vector databases (Pinecone) | 01 |
| LangChain / RAG | 01, 02 |
| LangGraph / AI agents | 02, 05, 06 |
| Hugging Face / transformers | 10 |
| LLMOps concepts | 11 |
| Responsible AI / AI ethics | 08, 09 |

## Definition of done (every project)
- [ ] README: problem, demo, architecture diagram, setup, **eval results table**, cost per request
- [ ] `CUSTOMER_BRIEF.md` for non-technical stakeholders
- [ ] Eval set (≥ 30 cases) scored with project 03
- [ ] Tests + lint passing in CI
- [ ] Limitations + "what I'd do next"

## Resume bullets (fill in real numbers after building)
- Built an advanced RAG system over N docs; hybrid search + reranking raised recall@5 from X% to Y% and faithfulness from A to B on a 75-question eval set.
- Designed a LangGraph multi-agent research system with parallel sub-agents, checkpointing, and cost budgets; measured +X% factual coverage vs single-agent at Y× cost.
- Built an LLM eval harness with calibrated LLM-as-judge (κ = 0.Z vs human labels) and bootstrap CIs; runs in CI and blocks regressions.
- Red-teamed my own agents with garak and an automated attacker LLM; layered guardrails cut attack success from X% to Y% at Z% false-positive rate.
- Shipped an LLM gateway with fallbacks, semantic caching, and OpenTelemetry tracing; cut cost N% with p95 latency under T ms.

## Optional extras
- AI PR review bot (GitHub Action), voice agent (speech in/out), GraphRAG over a knowledge graph, text-to-SQL agent with eval set
