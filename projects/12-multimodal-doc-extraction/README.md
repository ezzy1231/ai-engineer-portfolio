# 12 · Multimodal Document Extraction Pipeline

**Customer story:** "We process thousands of invoices and contracts as PDFs and scans, and re-type them by hand."

## What to build
- PDFs and images → **vision-language model** → fields in a strict JSON schema (structured outputs) → validation (Pydantic) → Postgres
- Compare: VLM directly vs OCR (Tesseract / docling) + text LLM
- Confidence scores and a review queue for low-confidence fields
- Batch processing (Message Batches API) + prompt caching; async queue for uploads

## Evaluation
- 40 labeled documents (including messy scans): field-level precision/recall, schema-valid rate
- Throughput and $ per document: sync vs batch, VLM vs OCR pipeline

## Skills shown
Multimodal models, structured extraction, data pipelines, batch processing
