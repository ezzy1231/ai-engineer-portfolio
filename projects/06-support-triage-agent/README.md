# 06 · Support Ticket Triage Agent (Tool Use + Human-in-the-Loop)

**Customer story:** "We get 500 tickets a day. Agents waste time tagging, searching the KB, and writing first replies."

## What to build
- Tool-calling agent: `search_kb`, `get_customer`, `get_order`, `create_refund` (**requires human approval**), `escalate`
- Structured classification output (category, priority, sentiment) using a JSON schema
- Draft replies that cite KB articles
- Approval dashboard: approve / edit / reject each proposed action
- Guardrails from project 08 in front of it (prompt injection hidden inside a ticket is a realistic attack)

## Evaluation
Run with project 04's benchmark: correct-tool rate, task success, unsafe-action rate (target 0), $ per ticket

## Skills shown
Function calling, structured outputs, human-in-the-loop design, production UX
