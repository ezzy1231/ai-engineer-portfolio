---
id: sla
title: Service Level Agreement
category: product
audience: public
path: /legal/sla
last_updated: 2026-01-05
---
# Service Level Agreement (SLA)

This SLA covers the availability of the Corvane API (`api.corvane.com`). It doesn't cover the Dashboard, the Corvane CLI, or third-party services such as card networks and banks.

## Uptime commitment

| Plan | Monthly uptime commitment | Support first response (urgent issues) |
|---|---|---|
| Standard | 99.9% (no service credits) | 24 hours |
| Growth | 99.95% | 4 hours |
| Enterprise | **99.99%** | **15 minutes, 24/7** |

**Uptime** = percentage of 1-minute intervals in a calendar month in which the API's error rate (5xx responses) was below 5%.

## Service credits

| Plan | Monthly uptime | Credit (% of that month's Corvane fees) |
|---|---|---|
| Growth | < 99.95% | 10% |
| Growth | < 99.5% | 25% |
| Enterprise | < 99.99% | 10% |
| Enterprise | < 99.9% | 25% |
| Enterprise | < 99.0% | 50% |

Credits are capped at 50% of monthly fees.

## Claiming a credit

Submit a claim through a support ticket within **30 days** after the end of the month in which the downtime happened. Include the affected `request_id` values or time ranges.

## Exclusions

- Scheduled maintenance announced at least **72 hours** in advance (maximum 4 hours per month)
- Problems caused by your code, network, or integration
- Rate-limited requests (`429`)
- Outages of card networks, banks, or other third parties
- Test mode
