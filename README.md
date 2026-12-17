# AI Engineer Portfolio: RAG · Evals · Agents · AI Safety · LLMOps

Production-style AI engineering projects built the way a **Forward Deployed Engineer** works:
start from a customer problem, ship a working system, **measure it with rigorous evals**, harden it
for safety, and run it reliably in production.

> Target role: **Associate AI Engineer for Developers (FDE)**

**Live demos:** [Docs Assistant (01)](https://corvane-rag.vercel.app) ·
[Agentic Assistant (02)](https://corvane-rag.vercel.app/agent/), hosted on Vercel with free models
([how it's deployed](deploy/vercel/README.md)).

## The client: Corvane Payments

Projects use a shared fictional client, **[Corvane Payments](company/corvane/README.md)**, a payments
API company with 29 realistic documents (API reference, pricing, SLA, security, KYC, support runbooks,
incident postmortems) and an internal database. Each project solves one of its problems, the way a
forward deployed engineer would work with one customer over several engagements.

## Projects by track

### 🔎 Retrieval (RAG)
| # | Project | Key techniques |
|---|---|---|
| 01 | [Advanced RAG with Retrieval Ablations](projects/01-advanced-rag) ✅ | Hybrid search, reranking, HyDE, contextual retrieval, recall@k / nDCG |
| 02 | [Agentic RAG with LangGraph](projects/02-agentic-rag) ✅ | Routing, corrective RAG, text-to-SQL, self-grading, parallel query decomposition |

### 📏 Evaluation
| # | Project | Key techniques |
|---|---|---|
| 03 | [LLM Evaluation Harness](projects/03-llm-eval-harness) ✅ | LLM-as-judge, judge calibration (Cohen's κ), bootstrap CIs, CI gates |
| 04 | [Agent Evaluation & Benchmarking](projects/04-agent-evaluation) | Trajectory evals, pass^k reliability, failure taxonomy |

### 🤖 Agents & Orchestration
| # | Project | Key techniques |
|---|---|---|
| 05 | [Multi-Agent Research System](projects/05-multi-agent-orchestration) | Orchestrator–workers, parallel sub-agents, checkpointing, budgets |
| 06 | [Support Triage Agent](projects/06-support-triage-agent) | Function calling, structured outputs, human-in-the-loop |
| 07 | [MCP Server for a Real API](projects/07-mcp-server) | Model Context Protocol, tool design, open-source package |

### 🛡️ AI Safety & Security
| # | Project | Key techniques |
|---|---|---|
| 08 | [Guardrails & Automated Red-Teaming](projects/08-guardrails-red-teaming) | Prompt-injection defense, PII redaction, garak/PyRIT, OWASP LLM Top 10 |
| 09 | [AI Safety Evaluation Suite](projects/09-safety-eval-suite) | Hallucination, calibration, over-refusal, bias, sycophancy, model card |

### ⚙️ Models & LLMOps
| # | Project | Key techniques |
|---|---|---|
| 10 | [Fine-Tuning vs Prompting](projects/10-fine-tuning-vs-prompting) | Hugging Face, LoRA/QLoRA, synthetic data, cost modeling |
| 11 | [LLMOps Gateway](projects/11-llmops-gateway) | Fallbacks, semantic cache, OpenTelemetry tracing, online evals, Docker |
| 12 | [Multimodal Document Extraction](projects/12-multimodal-doc-extraction) | Vision-language models, structured extraction, batch processing |

## How the projects connect

```
            ┌──────────── 11 LLMOps Gateway (routing, cache, tracing) ────────────┐
            │                                                                       │
  01/02 RAG ─┼─ 05 Multi-agent ─ 06 Triage agent ─ 07 MCP ─ 10 Fine-tune ─ 12 Extract
            │                                                                       │
            ├──── 03 Eval harness + 04 Agent evals  (score every project) ──────────┤
            └──── 08 Guardrails + 09 Safety evals   (harden every project) ─────────┘
```

Every project is scored by the eval harness and protected by the guardrails, so the repo reads
as **one platform** rather than 12 separate demos.

## Standard for every project
- Demo link or 2-minute video, architecture diagram, one-command setup
- Eval set with numbers in the README (quality, latency, $ per request)
- Tests + lint in GitHub Actions; secrets only in env vars
- `CUSTOMER_BRIEF.md` (one page for non-technical readers) and a "limitations / next steps" section

## Stack
Python · TypeScript · Claude API · OpenAI API · LangChain / LangGraph · LlamaIndex · Hugging Face
(transformers, peft, trl) · pgvector / Pinecone · FastAPI · Redis · Docker · Langfuse / OpenTelemetry ·
garak / PyRIT · GitHub Actions

See [ROADMAP.md](ROADMAP.md) for build order and resume bullets.
