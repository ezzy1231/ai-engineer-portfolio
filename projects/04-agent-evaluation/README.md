# 04 · Agent Evaluation & Benchmarking

**Customer story:** "Our agent passes the demo but fails in ways we can't see. How do we know it's ready to ship?"

## What to build
- A small benchmark for the agents in projects 05 and 06: 50 tasks inside a simulated environment (mock CRM, orders DB, KB)
- Metrics:
  - **task success** (checked against the environment's final state, not only the agent's text)
  - **trajectory evaluation**: correct tools, correct arguments, unnecessary steps
  - **pass^k** reliability: run each task k times; how often does it succeed every time?
  - cost, latency, and step count per task
  - **policy violations** (e.g. refund without approval)
- Failure taxonomy: label 30 failures and group them (bad retrieval, wrong tool, hallucinated argument, gave up early…)
- Compare models and prompts; show which fixes moved which failure category

## Skills shown
Agent evals, simulation environments, reliability measurement, error analysis
