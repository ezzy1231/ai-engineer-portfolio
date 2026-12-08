---
id: errors
title: Errors
category: developer
audience: public
path: /docs/errors
last_updated: 2026-01-20
---
# Errors

Corvane uses HTTP status codes: `2xx` success, `4xx` a problem with the request, `5xx` a problem on Corvane's side (rare).

## HTTP status codes

| Code | Meaning |
|---|---|
| 200 | OK |
| 400 | Bad request: a required parameter is missing or invalid. |
| 401 | Unauthorized: no valid API key. |
| 402 | Request failed: parameters were valid but the request failed (for example, a card decline). |
| 403 | Forbidden: the key doesn't have permission. |
| 404 | Not found. |
| 409 | Conflict: usually an idempotency key reused with different parameters. |
| 429 | Too many requests: see Rate Limits. |
| 500, 502, 503, 504 | Server error. Safe to retry with the same idempotency key. |

## Error object

```json
{
  "error": {
    "type": "card_error",
    "code": "card_declined",
    "decline_code": "insufficient_funds",
    "message": "Your card has insufficient funds.",
    "param": null,
    "request_id": "req_8KqLm2c9Xw"
  }
}
```

## Error types

| Type | Description |
|---|---|
| `api_error` | Something went wrong on Corvane's side. |
| `authentication_error` | Invalid or missing API key. |
| `card_error` | The card can't be charged. The `message` is safe to show to the customer. |
| `idempotency_error` | Idempotency key misuse. |
| `invalid_request_error` | Invalid parameters. |
| `rate_limit_error` | Too many requests. |

## Common codes

| Code | What to do |
|---|---|
| `card_declined` | Check `decline_code`. Ask the customer for another payment method. |
| `expired_card` | Ask for a new card. |
| `incorrect_cvc` | Ask the customer to re-enter the CVC. |
| `amount_too_small` | Minimum is $0.50 USD or equivalent. |
| `amount_too_large` | Maximum is $999,999.99 per payment. |
| `payment_already_captured` | The payment was already captured. |
| `authorization_expired` | Manual-capture payment not captured within 7 days. |
| `charge_disputed` | You tried to refund a disputed payment. |
| `idempotency_conflict` | Same `Idempotency-Key`, different parameters. Use a new key. |
| `insufficient_permissions` | Restricted key lacks permission. |
| `rate_limited` | Slow down and retry after `Retry-After` seconds. |

## Decline codes

`insufficient_funds`, `lost_card`, `stolen_card`, `do_not_honor`, `generic_decline`, `fraudulent`, `card_velocity_exceeded`. For `lost_card`, `stolen_card`, and `fraudulent`, show customers the generic message "Your card was declined" rather than the specific reason.

Always log `request_id`. Corvane support needs it to investigate a request.
