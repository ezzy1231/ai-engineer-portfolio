# AI Engineer Portfolio: Forward Deployed Engineering

Production-style AI projects built the way a **Forward Deployed Engineer (FDE)** works: start from a
customer problem, ship a working integration quickly, measure it with evals, and write it up so
another engineer (or a customer) can pick it up.

> Target role: **Associate AI Engineer for Developers (FDE)**

## What every project here shows

| Signal recruiters look for | How each project proves it |
|---|---|
| Ships real, working software | Deployed demo link + one-command local setup |
| LLM engineering beyond "call the API" | Tool use, RAG, structured outputs, prompt caching, streaming |
| Measures quality | An eval set + scores in the README, run in CI |
| Thinks about cost and latency | Token/cost/latency table per request |
| Customer-facing communication | A short "customer brief" and a design doc per project |
| Production hygiene | Tests, typed code, logging, error handling, secrets in env vars |

## Projects

| # | Project | Core skill | Status |
|---|---|---|---|
| 01 | [Docs Copilot (RAG with citations)](projects/01-docs-copilot-rag) | Retrieval, grounding, evals | Planned |
| 02 | [Support Ticket Triage Agent](projects/02-support-triage-agent) | Agents, tool use, human-in-the-loop | Planned |
| 03 | [MCP Server for a Real API](projects/03-mcp-server-integration) | Developer platform, MCP, integrations | Planned |
| 04 | [LLM Eval & Regression Harness](projects/04-llm-eval-harness) | Evals, LLM-as-judge, CI gates | Planned |
| 05 | [AI PR Review Bot](projects/05-pr-review-bot) | GitHub Actions, developer workflow | Planned |
| 06 | [Document Extraction Pipeline](projects/06-document-extraction-pipeline) | Structured outputs, batch, cost control | Planned |

See [ROADMAP.md](ROADMAP.md) for build order and timeline.

## Stack

- **LLM:** Claude API (Anthropic SDK), Python and TypeScript
- **Backend:** FastAPI / Next.js route handlers
- **Data:** Postgres + pgvector (or Chroma locally)
- **Deploy:** Vercel / Fly.io / Render
- **Quality:** pytest, ruff, GitHub Actions

## Repo layout

```
projects/        one folder per project, each with its own README, code, evals
shared/          small reusable helpers (LLM client wrapper, logging, cost tracking)
ROADMAP.md       build order, milestones, and what to put on the resume
```

## Running locally

```bash
cp .env.example .env   # add your ANTHROPIC_API_KEY
cd projects/<project>
# follow that project's README
```
