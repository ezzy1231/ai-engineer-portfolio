# Roadmap

Build in this order. Each project reuses what the previous one built, so the work compounds.

| Order | Project | Why this order | Time |
|---|---|---|---|
| 1 | 04 · LLM Eval Harness (small first version) | You need evals for everything after it | 3–4 days |
| 2 | 01 · Docs Copilot (RAG) | The most-asked-about AI project in interviews | 1–1.5 weeks |
| 3 | 02 · Support Triage Agent | Shows agents + tool use, the core FDE skill | 1–1.5 weeks |
| 4 | 03 · MCP Server | Shows you can build *for developers*, not just with LLMs | 4–5 days |
| 5 | 06 · Document Extraction | Shows cost/throughput thinking (batch, caching) | 4–5 days |
| 6 | 05 · PR Review Bot | Quick win that lives in a real dev workflow | 3 days |

**If you only have time for three:** 01, 02, 03 — and give each a small eval suite.

## Definition of done (every project)

- [ ] README: problem, demo GIF/link, architecture diagram, how to run, eval results, cost per request
- [ ] `CUSTOMER_BRIEF.md`: one page written for a non-technical stakeholder
- [ ] Eval set (≥ 30 cases) with scores reported in the README
- [ ] Tests + lint passing in GitHub Actions
- [ ] Deployed demo or a recorded 2-minute walkthrough video
- [ ] Known limitations and "what I'd do next" section

## Resume bullets (fill in real numbers once built)

- Built a RAG docs assistant with citations over N pages; raised answer faithfulness from X% to Y% on a 50-question eval set by adding hybrid search + reranking.
- Shipped a support-triage agent with 5 tools and human approval for refunds; auto-resolved X% of test tickets at $0.0Z per ticket.
- Authored an open-source MCP server for <API>, used from Claude Code and Claude Desktop.
- Built an eval harness running in CI that blocks prompt changes that regress quality by more than N points.

## Interview prep tie-ins

For each project be ready to explain: why this architecture, what failed first, how you measured it,
what it costs, and how you'd roll it out to a customer with 10x the data.
