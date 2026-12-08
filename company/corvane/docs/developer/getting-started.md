---
id: getting-started
title: Getting Started with the Corvane API
category: developer
audience: public
path: /docs/getting-started
last_updated: 2026-05-14
---
# Getting Started with the Corvane API

The Corvane API is a REST API. It accepts JSON request bodies, returns JSON responses, and uses standard HTTP status codes and verbs.

## Base URL

All requests go to:

```
https://api.corvane.com/v2
```

The `v2` path is the major API generation. Within v2, breaking changes are released as dated API versions (see API Versioning).

## Test mode and live mode

Every Corvane account has two independent environments:

| Mode | Secret key prefix | Publishable key prefix | Moves real money |
|---|---|---|---|
| Test | `cvn_test_` | `cvn_pk_test_` | No |
| Live | `cvn_live_` | `cvn_pk_live_` | Yes |

Objects created in test mode can't be used in live mode, and the reverse. Live mode is enabled only after your business passes verification (see KYC and Onboarding Requirements).

## Your first payment

1. Create an account in the Corvane Dashboard and copy your test secret key from **Developers → API keys**.
2. Install an official SDK (Python, Node.js, Go, Java, or Ruby) or call the API directly.
3. Create a payment with a test token:

```bash
curl https://api.corvane.com/v2/payments \
  -u cvn_test_51Hx...: \
  -H "Idempotency-Key: 6f1c2b2e-order-1042" \
  -d amount=2500 \
  -d currency=usd \
  -d payment_method=tok_visa \
  -d confirm=true
```

4. Check the response: `status` should be `succeeded`.
5. Add a webhook endpoint so your system learns about asynchronous events such as refunds, disputes, and payouts.

## Amounts

All amounts are integers in the currency's **minor unit**. `amount=2500` with `currency=usd` is $25.00. Zero-decimal currencies such as JPY use the whole amount (`amount=2500` with `currency=jpy` is ¥2,500).

## Next steps

- Authentication: API keys, restricted keys, and key rotation
- Payments API: creating, confirming, and capturing payments
- Webhooks: receiving and verifying events
- Testing: test tokens and test bank accounts
