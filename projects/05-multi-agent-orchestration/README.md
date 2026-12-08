# 05 · Multi-Agent Research System (Orchestration)

**Customer story:** "Analysts spend days compiling competitive research reports from many sources."

## What to build
- **Orchestrator–worker pattern**: a lead agent plans, starts parallel sub-agents (search, read, extract), then a writer and a critic agent
- Compare orchestration styles on the same tasks: **single agent vs supervisor vs hierarchical**
- Shared state + memory (short-term scratchpad, long-term vector memory)
- Built in **LangGraph** (also try the **Claude Agent SDK** or OpenAI Agents SDK and write down the differences)
- Controls: token/cost budget per run, max depth, timeouts, retries with backoff, **human approval node** before the final report
- Checkpointing, so a crashed run resumes instead of starting over
- Live trace UI showing which agent is doing what

## Evaluation
- 20 research questions with reference facts: factual coverage, citation accuracy, cost, wall-clock time
- Does multi-agent actually beat single-agent? Report it honestly either way

## Skills shown
Agent orchestration, parallelism, state management, fault tolerance, cost control
