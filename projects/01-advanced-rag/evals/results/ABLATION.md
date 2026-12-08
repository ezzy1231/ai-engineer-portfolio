| Pipeline | Recall@5 | MRR | nDCG@5 | Hit@1 | Multi-hop recall | Trap recall | p50 latency |
|---|---|---|---|---|---|---|---|
| 1 Fixed chunks + dense | 0.955 | 0.890 | 0.900 | 0.821 | 0.792 | 1.000 | 19 ms |
| 2 Markdown chunks + dense | 0.968 | 0.927 | 0.929 | 0.872 | 0.875 | 1.000 | 21 ms |
| 3 Markdown chunks + BM25 | 0.962 | 0.894 | 0.893 | 0.821 | 0.833 | 1.000 | 0 ms |
| 4 Hybrid (dense + BM25, RRF) | 0.981 | 0.918 | 0.927 | 0.859 | 0.875 | 1.000 | 22 ms |
| 5 Hybrid + reranker | 0.994 | 0.948 | 0.953 | 0.910 | 0.958 | 1.000 | 3712 ms |
| 6 Parent-child + hybrid + reranker | 0.994 | 0.948 | 0.953 | 0.910 | 0.958 | 1.000 | 3368 ms |
| 7 HyDE (dense) + reranker | _needs ANTHROPIC_API_KEY_ | | | | | | |
| 8 Multi-query hybrid + reranker | _needs ANTHROPIC_API_KEY_ | | | | | | |
| 9 Contextual chunks + hybrid + reranker | _needs ANTHROPIC_API_KEY_ | | | | | | |

- **Internal-doc leakage in public mode:** 0 of 91 questions
- **"Don't know" signal (reranker score) AUROC:** 0.795 — at threshold 0.01, 100% of answerable questions reach the LLM and 0% of unanswerable ones are refused before any LLM call.
