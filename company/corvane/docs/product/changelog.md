---
id: changelog
title: Changelog
category: product
audience: public
path: /changelog
last_updated: 2026-05-20
---
# Changelog

## 2026-05-20
- Added `payment.risk.level` filtering to `GET /v2/payments/search`.
- The Dashboard request log now shows the API version used for each request.

## 2026-04-02
- **Instant Payouts maximum raised from $5,000 to $10,000** per payout.
- Pricing page updated: custom Radar rules are now free on the Growth plan.

## 2026-03-31
- Python SDK 4.x reached end of support.

## 2026-03-12
- Webhook delivery delays between 14:05 and 16:52 UTC. No events were lost. See the status page for details.

## 2026-01-20
- **New API version `2026-01-20`.** See API Versioning for breaking changes.
- API version `2024-06-01` deprecated; end of support September 15, 2026.

## 2025-11-18
- ACH payments failed for 52 minutes due to a bank-partner connection issue. Affected payments returned `api_error` and could be retried safely.

## 2025-09-10
- **Live-mode rate limit raised from 50 to 100 requests per second** per account. Test mode stays at 25 requests per second.

## 2025-06-30
- Cursor pagination available on all list endpoints.

## 2025-03-15
- **New API version `2025-03-15`.** `payment.charges` replaced by `payment.latest_charge`.

## 2025-01-08
- Webhook endpoint limit raised from 10 to 16 per mode.

## 2024-10-01
- TLS 1.0 and 1.1 support removed. All requests require TLS 1.2 or later.

## 2024-06-01
- API version `2024-06-01` released. Live-mode rate limit is **50 requests per second**.
