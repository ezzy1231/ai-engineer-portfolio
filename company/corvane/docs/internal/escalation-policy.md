---
id: escalation-policy
title: Support Severity and Escalation Policy (Internal)
category: internal
audience: internal
path: /internal/support/escalation-policy
last_updated: 2026-04-20
---
# Support Severity and Escalation Policy

**Internal: do not share this document with customers.**

## Severity levels

| Severity | Definition | First response | Update cadence | Who is paged |
|---|---|---|---|---|
| **SEV1** | Full API outage, OR payment failure rate above 5% platform-wide, OR data exposure | **15 minutes**, 24/7 | Every **30 minutes** | On-call incident commander + engineering on-call |
| **SEV2** | Major feature degraded (webhooks delayed, payouts delayed, one region slow), or one Enterprise customer fully blocked | **1 hour**, 24/7 | Every 2 hours | Owning team's on-call |
| **SEV3** | Single customer issue with a workaround, non-urgent bug | 4 business hours | Daily | None (ticket queue) |
| **SEV4** | Questions, feature requests | 1 business day | As needed | None |

## Escalation paths

- **Tier 1 Support** handles SEV3/SEV4 and first triage.
- **Tier 2 (Technical Support Engineers)**: escalate when the issue needs request-log analysis, reproduction, or affects more than one customer.
- **Engineering on-call**: escalate through the incident tool for SEV1/SEV2. Never page engineering directly in chat.
- **Risk Operations**: any question about held funds, account closures, or risk reviews. Support must **never** tell merchants the specific reason for a risk review.

## Enterprise customers

For any SEV1 or SEV2 affecting an Enterprise customer, notify the customer's **Technical Account Manager (TAM)** within 30 minutes. Enterprise SEV1 incidents need a written customer summary within 2 business days and a full postmortem within **5 business days**.

## Goodwill credits

- Tier 1 can approve fee refunds (goodwill credits) of up to **$250 per merchant per quarter**.
- Up to $2,500 needs a support manager's approval.
- Above $2,500 needs the Director of Support.
- Goodwill credits never apply to dispute fees for disputes the merchant lost.
