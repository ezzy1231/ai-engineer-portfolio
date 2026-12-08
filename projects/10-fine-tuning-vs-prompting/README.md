# 10 · Fine-Tuning vs Prompting vs RAG (Hugging Face)

**Customer story:** "Should we fine-tune a small model or keep paying for a big one?"

## What to build
- One task (e.g. support-ticket classification or entity extraction) solved four ways:
  1. zero-shot frontier model
  2. few-shot frontier model
  3. **LoRA / QLoRA fine-tuned small open model** (Llama, Qwen or Mistral, using Hugging Face `transformers` + `peft` + `trl`)
  4. a classic baseline (TF-IDF + logistic regression, or a fine-tuned DistilBERT)
- Synthetic training data generated with an LLM, then filtered and deduplicated
- Serve the fine-tuned model with vLLM or the HF Inference API

## Evaluation
- Accuracy/F1, latency, $ per 1,000 requests, and training cost for each approach
- A decision chart: which approach wins at which traffic volume

## Skills shown
Hugging Face, PEFT/LoRA, synthetic data, model selection, cost modeling
