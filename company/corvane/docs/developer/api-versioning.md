---
id: api-versioning
title: API Versioning
category: developer
audience: public
path: /docs/api-versioning
last_updated: 2026-01-20
---
# API Versioning

Within API v2, Corvane releases backwards-incompatible changes as **dated versions**. Your account has a default version, set when you made your first API request. Override it per request with the header:

```
Corvane-Version: 2026-01-20
```

## Supported versions

| Version | Released | Status | End of support |
|---|---|---|---|
| `2026-01-20` | January 20, 2026 | Latest | — |
| `2025-03-15` | March 15, 2025 | Supported | July 20, 2027 |
| `2024-06-01` | June 1, 2024 | Deprecated | **September 15, 2026** |

**Support policy:** a version is supported for **18 months** after the next version is released. Requests with a version past end of support return `400` with code `api_version_unsupported`.

## Breaking changes by version

### 2026-01-20
- `refund.reason` no longer accepts `other`. Use `requested_by_customer` or omit it.
- Webhook events include `data.previous_attributes` for `*.updated` events.
- `payment.risk_score` was moved to `payment.risk.score`, with the new `payment.risk.level` field.

### 2025-03-15
- `payment.charges` (a list) was removed and replaced by `payment.latest_charge` (an ID).
- Amounts on `payout` objects are always positive. Direction is shown by `payout.type`.
- List endpoints' default `limit` changed from 25 to 10.

## Upgrading

1. Read the changes between your version and the latest.
2. Test in test mode by sending the `Corvane-Version` header.
3. Update your webhook endpoints' API version (each endpoint has its own version).
4. Upgrade your account default in **Developers → API version**. You can roll back within **72 hours**.
