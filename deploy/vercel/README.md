# Deploying the Corvane demos to Vercel

Live at **https://corvane-rag.vercel.app** (Docs Assistant) and
**https://corvane-rag.vercel.app/agent/** (Agentic Assistant). Both apps run in one Python function.

## What changes in the cloud

A Vercel function must stay under 500 MB. The local stack (PyTorch ~1 GB, a 1.1 GB reranker, a Qdrant
folder) doesn't fit, so the deployed build swaps parts without changing the design:

| | Local | Vercel |
|---|---|---|
| Embeddings | bge-small-en-v1.5, PyTorch | bge-small-en-v1.5, quantized ONNX (fastembed) |
| Vector store | Qdrant (local folder) | Vectors precomputed at build time, NumPy dot product |
| Reranker | bge-reranker-base (1.1 GB) | ms-marco-MiniLM-L6 (80 MB, ONNX) |
| Keyword search, fusion, prompts, agent graph | same | same |

The swap was measured on the same eval set: retrieval quality is the same or slightly better, and
3× faster (see [project 01's README](../../projects/01-advanced-rag/README.md#cloud-deployment-pipeline)).
The switches are the `MODEL_RUNTIME=onnx` and `VECTOR_STORE=numpy` settings, so the same code runs both ways.

## Running a public demo on free API keys

- **Model fallbacks.** Free tiers cap tokens per model per day. The function sets `FALLBACK_MODELS`, so
  when gpt-oss-120b is used up it answers with gpt-oss-20b, then Qwen (each Groq model has its own
  quota), then Gemini, then OpenRouter. Evaluations never use fallbacks, so their scores stay single-model.
- **Per-visitor limit.** 20 questions per hour per IP (`ASKS_PER_HOUR`), so one visitor can't use up
  the shared quota.
- **Friendly errors.** If every model is rate-limited, the chat says so instead of failing silently.
- **Keys** live only in Vercel's encrypted environment variables (`GROQ_API_KEY`, `GEMINI_API_KEY`,
  `OPENROUTER_API_KEY`), never in the bundle or the repo.

## Deploy

```bash
# 1. Assemble deploy/vercel/build/: code, UIs, corpus, database, precomputed vectors, ONNX models
uv run --no-project --python 3.12 --with-requirements deploy/vercel/requirements.txt \
    python deploy/vercel/prepare.py

# 2. One-time: create the project and add keys (each command prompts for the value)
cd deploy/vercel/build
npx vercel link --project corvane-rag
npx vercel env add GROQ_API_KEY production

# 3. Deploy
npx vercel deploy --prod
```

Files: [`app.py`](app.py) (entrypoint: mounts both apps, rate limit, cloud settings),
[`prepare.py`](prepare.py) (builds the bundle), [`requirements.txt`](requirements.txt) (no PyTorch),
[`vercel.json`](vercel.json) (FastAPI preset, 300 s max duration for agent runs).
