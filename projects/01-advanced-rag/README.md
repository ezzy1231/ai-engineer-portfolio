# 01 · Advanced RAG with Retrieval Ablations

**Customer story:** "Our developers can't find answers in 2,000 pages of API docs, and our first RAG prototype gives confident wrong answers."

## What to build
- Ingestion pipeline: HTML/Markdown/PDF loaders, **recursive + semantic chunking**, parent–child chunks, metadata (section, URL, version)
- Embeddings (OpenAI / Voyage / open-source `bge`) in a vector DB (**pgvector or Pinecone**)
- Retrieval techniques, each behind a flag so you can compare them:
  - dense vs **hybrid (BM25 + dense, reciprocal rank fusion)**
  - **query rewriting / multi-query**, **HyDE**
  - **contextual retrieval** (an LLM adds context to each chunk before it's embedded)
  - **cross-encoder reranking** (`bge-reranker` or Cohere Rerank)
- Answers with inline citations; refuses when retrieved context is weak (similarity threshold)
- Streaming FastAPI endpoint + small chat UI

## Evaluation (the part recruiters care about)
- 75-question golden set: answerable, multi-hop, and unanswerable questions
- Retrieval: **recall@k, MRR, nDCG**
- Generation: **faithfulness, answer relevance, context precision** (RAGAS-style, plus your own judge from project 03)
- **Ablation table** in this README: each technique's effect on quality, latency, and cost

## Skills shown
LangChain or LlamaIndex, embeddings, vector databases, chunking strategy, reranking, RAG evaluation
