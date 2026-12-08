# 05 · AI PR Review Bot

**Customer story:** "Senior engineers spend hours on first-pass code review."

## Scope
- GitHub Action: on pull request, fetch the diff, send focused chunks to Claude, post inline review comments
- Config file for team rules (e.g. "no print statements", "all endpoints need auth")
- Skips generated/huge files, limits comments to high-confidence findings, avoids repeating itself on re-runs

## Evals
- 20 seeded PRs with known bugs: catch rate, false-positive rate, cost per PR

## Stack
TypeScript or Python, GitHub Actions, Octokit / PyGithub, Claude API
