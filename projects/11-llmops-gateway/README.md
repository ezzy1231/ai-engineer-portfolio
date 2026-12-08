# 11 · LLMOps Gateway: Observability, Caching, Fallbacks

**Customer story:** "Our LLM bill doubled, and when the provider is slow our app goes down."

## What to build
- FastAPI gateway in front of every project in this repo
- **Multi-provider routing** with fallbacks (Claude → OpenAI → local model), retries, circuit breaker
- **Semantic cache** (embedding similarity) + exact cache in Redis; prompt caching for long system prompts
- Rate limits and cost budgets per API key
- **Tracing** with OpenTelemetry → Langfuse / Phoenix: tokens, latency, cost per request
- **Online evals**: sample 5% of live traffic and score it with project 03's judges; alert on drift
- Prompt registry with versions and A/B tests
- Docker Compose, GitHub Actions CI/CD, deployed to the cloud

## Evaluation
Load test (Locust): p50/p95 latency, cache hit rate, $ saved, behavior during a simulated provider outage

## Skills shown
LLMOps, observability, reliability engineering, Docker, CI/CD, cost optimization
