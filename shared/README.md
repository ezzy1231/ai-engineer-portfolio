# shared

Small helpers reused across projects:
- `llm.py` — thin Claude client wrapper (retries, timeouts, token + cost logging)
- `tracing.py` — structured logs for each call / tool call
- `evals/` — common scorers once project 04 is built

Default model: `claude-sonnet-5-5` (use `claude-haiku-5-5` for cheap classification/judging, `claude-opus-5-5` for hard reasoning).
