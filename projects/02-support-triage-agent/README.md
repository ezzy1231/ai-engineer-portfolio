# 02 · Support Ticket Triage Agent

**Customer story:** "We get 500 tickets a day. Agents waste time tagging, searching the knowledge base, and writing first replies."

## Scope
- Agent loop with tools: `search_kb`, `get_customer`, `get_order`, `create_refund` (needs human approval), `escalate`
- Classifies ticket (category, priority, sentiment), drafts a reply, cites KB articles
- Human-in-the-loop dashboard: approve / edit / reject each action
- Full trace view of every tool call (inputs, outputs, tokens, latency)

## Evals
- 40 synthetic tickets with expected category, tool calls, and outcome
- Metrics: classification accuracy, correct-tool rate, unsafe-action rate (must be 0), cost per ticket

## Stack
Python or TypeScript, Claude tool use, SQLite/Postgres mock CRM, simple React dashboard
