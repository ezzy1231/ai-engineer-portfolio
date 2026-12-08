# 04 · LLM Eval & Regression Harness

**Customer story:** "We changed a prompt last week and quality dropped. Nobody noticed for 3 days."

## Scope
- Dataset format (JSONL) of inputs + expected outputs or rubrics
- Scorers: exact match, regex/JSON-schema checks, embedding similarity, LLM-as-judge with a written rubric
- Compare prompt versions / models side by side; HTML report
- GitHub Action that runs evals on every PR and fails if the score drops more than a threshold

## Show
- Judge agreement with your own labels on 30 cases (is the judge trustworthy?)
- Cost and runtime of a full eval run

## Stack
Python, pytest-style CLI, Claude API (Message Batches for cheap bulk runs), GitHub Actions
