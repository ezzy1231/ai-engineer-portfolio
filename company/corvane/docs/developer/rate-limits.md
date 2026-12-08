---
id: rate-limits
title: Rate Limits
category: developer
audience: public
path: /docs/rate-limits
last_updated: 2025-09-10
---
# Rate Limits

Corvane limits the number of API requests per account to keep the platform stable for everyone.

## Default limits

| Mode / endpoint | Limit |
|---|---|
| Live mode, all endpoints combined | **100 requests per second** |
| Test mode, all endpoints combined | **25 requests per second** |
| Search endpoints (`/v2/*/search`) | **20 requests per second** (live and test) |
| File uploads (`/v2/files`) | **10 requests per second** |

Limits apply per account. Connect platforms: requests made with the `Corvane-Account` header count toward the **platform's** limit.

Enterprise customers can request higher live-mode limits, up to **500 requests per second**, through their technical account manager.

## When you hit the limit

Corvane returns `429 Too Many Requests` with error code `rate_limited`, and these headers:

| Header | Meaning |
|---|---|
| `Retry-After` | Seconds to wait before retrying. |
| `Corvane-RateLimit-Limit` | Your limit per second. |
| `Corvane-RateLimit-Remaining` | Requests left in the current window. |

## Best practices

- Retry `429` responses with exponential backoff and jitter. The official SDKs retry automatically (2 retries by default).
- Don't poll for status changes. Use webhooks.
- Use list endpoints with `limit=100` instead of fetching objects one by one.
- Spread batch jobs out instead of bursting.
- Load test against test mode, keeping in mind its lower limit, or ask support for a temporary test-mode increase.
