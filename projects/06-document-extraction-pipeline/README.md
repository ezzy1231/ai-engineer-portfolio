# 06 · Document Extraction Pipeline

**Customer story:** "We process thousands of invoices/contracts as PDFs and re-type them into our system."

## Scope
- Upload PDFs → extract fields to a strict JSON schema (structured outputs / tool-use schema) → validate → store
- Confidence flags and a review queue for low-confidence fields
- Batch mode using the Message Batches API; prompt caching for the shared instructions
- Cost and throughput report: docs/minute and $/doc, sync vs batch

## Evals
- 30 labeled documents: field-level precision/recall, schema-valid rate

## Stack
Python, FastAPI, Claude API (PDF input), Postgres, simple review UI
