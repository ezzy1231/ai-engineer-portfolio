# 01 · Docs Copilot (RAG with Citations)

**Customer story:** "Our developers can't find answers in our 2,000-page API docs. Support gets the same questions every day."

## Scope
- Ingest a real public doc set (e.g. FastAPI, Stripe, or Supabase docs): chunk, embed, store in pgvector
- Chat UI that answers with **inline citations** linking to the source page
- Says "I don't know" when retrieval finds nothing relevant
- Hybrid search (BM25 + vector) and a reranking step

## Evals
- 50 hand-written Q&A pairs: retrieval recall@5, answer correctness, citation accuracy, refusal rate
- Compare: vector-only vs hybrid vs hybrid + rerank (put the table in this README)

## Stretch
- Prompt caching for the system prompt; streaming responses; feedback buttons logged to the DB

## Stack
Python, FastAPI, Postgres + pgvector, Claude API, Next.js frontend, deployed on Vercel/Fly.io
