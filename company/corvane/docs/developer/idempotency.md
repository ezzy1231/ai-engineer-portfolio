---
id: idempotency
title: Idempotent Requests
category: developer
audience: public
path: /docs/idempotency
last_updated: 2025-12-02
---
# Idempotent Requests

Network errors happen. Idempotency lets you safely retry a request without performing the same operation twice, such as charging a customer twice.

## How it works

Send an `Idempotency-Key` header with any `POST` request:

```
Idempotency-Key: 6f1c2b2e-order-1042
```

Corvane saves the status code and body of the first response for that key. Later requests with the same key return the saved response, including saved errors such as `400` or `402`.

- Keys can be up to **255 characters**. Use a UUID v4 or an ID derived from your own order ID.
- Keys are stored for **24 hours**. After that, a reused key is treated as a new request.
- If you reuse a key with **different parameters**, Corvane returns `409` with code `idempotency_conflict`.
- If a request with the same key is still in progress, Corvane returns `409` with code `idempotency_in_progress`. Wait and retry.
- `5xx` responses are **not** saved, so retrying after a server error runs the request again.

`GET` and `DELETE` requests are idempotent by definition and ignore the header.

## SDK behavior

Official SDKs (Python 5.x+, Node.js 7.x+, Go v4+, Java 6.x+) automatically add an idempotency key to every `POST` and reuse it on automatic retries.
