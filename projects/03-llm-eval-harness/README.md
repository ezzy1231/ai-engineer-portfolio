# 03 · LLM Evaluation Harness

**Customer story:** "We changed a prompt last week and quality dropped. Nobody noticed for 3 days."

## What to build
- Dataset format (JSONL) with versioning; test-case tags (topic, difficulty, adversarial)
- Scorers: exact/regex, **JSON-schema validity**, embedding similarity, **LLM-as-judge with written rubrics**, **pairwise comparison**
- **Judge calibration**: hand-label 50 cases, report agreement with **Cohen's kappa**; test for position and length bias by swapping answer order
- Statistics: **bootstrap confidence intervals**, so "v2 is better" is a real claim and not noise
- Compare prompts × models side by side; HTML report
- **CI gate**: a GitHub Action fails the PR if the score drops more than the threshold
- Bulk runs using the Message Batches API (about 50% cheaper)

## Skills shown
Eval design, LLM-as-judge, statistics, CI/CD for prompts. This harness scores every other project in this repo.
