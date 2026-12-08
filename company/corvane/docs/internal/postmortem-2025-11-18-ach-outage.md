---
id: postmortem-2025-11-18-ach-outage
title: Postmortem - ACH Processing Outage, November 18, 2025 (Internal)
category: internal
audience: internal
path: /internal/postmortems/2025-11-18
last_updated: 2025-11-25
---
# Postmortem: ACH Processing Outage (November 18, 2025)

**Severity:** SEV1 · **Duration:** 52 minutes (09:14–10:06 UTC) · **Incident commander:** L. Moreau

## Summary

All new ACH Direct Debit payments failed for 52 minutes and returned `api_error`. About **11,400** ACH payment attempts failed. Card payments, refunds, and payouts were not affected. Because the failures happened before any money moved, merchants could retry the payments safely with the same idempotency key.

It was a SEV1 because ACH payment failures were above 5% for the ACH product.

## Root cause

The mutual-TLS client certificate used to connect to Corvane's ACH bank partner **expired**. The certificate had a 1-year validity, and the renewal reminder was sent to the mailbox of an engineer who had left the company.

## Timeline (UTC)

- 09:14: Certificate expires; ACH requests to the bank partner start failing.
- 09:16: Alert: ACH error rate above 20%.
- 09:21: SEV1 declared; status page updated.
- 09:48: Expired certificate identified.
- 10:02: New certificate issued and deployed.
- 10:06: ACH success rate back to normal.

## Action items

| Action | Owner | Due |
|---|---|---|
| Move all partner certificates to the automated certificate inventory with alerts 30, 14, and 3 days before expiry | Platform Security | 2025-12-15 (done) |
| Certificate renewal alerts go to team channels, never to personal mailboxes | Platform Security | 2025-12-01 (done) |
| Add a synthetic ACH test transaction every 5 minutes | Payments Core | 2026-01-15 (done) |
| Customer-facing changelog entry | Developer Experience | 2025-11-19 (done) |
