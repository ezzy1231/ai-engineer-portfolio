---
id: runbook-webhook-failures
title: Runbook - Webhook Delivery Failures (Internal)
category: internal
audience: internal
path: /internal/runbooks/webhook-failures
last_updated: 2026-03-20
---
# Runbook: Webhook Delivery Failures

**Internal: for Support and Technical Support Engineers.**

## 1. Check the endpoint in Corvane Console

Open the merchant's account in **Corvane Console → Webhooks**. Look at:
- Endpoint status (enabled / disabled)
- Last 50 delivery attempts with status code and response time
- Signing secret age (rotated recently?)

## 2. Match the symptom to the cause

| What you see | Likely cause | What to tell the merchant |
|---|---|---|
| Status 400/401 from the merchant's server, "signature mismatch" in their logs | They parse JSON before verifying, so the raw body changed | Verify with the **raw body**, use the SDK helper |
| Their server says the timestamp is too old | Server clock skew of more than 5 minutes | Sync the server clock with NTP |
| Timeouts | Their handler does slow work before responding | Return 2xx within 10 seconds; move work to a queue |
| TLS handshake errors | Expired certificate or TLS below 1.2 | Renew the certificate; enable TLS 1.2+ |
| 404 | Wrong URL or the route was removed in a deploy | Fix the URL in the Dashboard |
| Endpoint disabled | Failing for 3 days | Fix the cause, then re-enable |

## 3. Replay events

- Merchants can replay events from **Dashboard → Webhooks → endpoint → Resend**.
- Support can bulk-replay up to 10,000 events for one endpoint from Console. Events older than **30 days** can't be replayed.
- Remind the merchant that replayed events may duplicate events they already processed. Their handler must be idempotent.

## 4. When to escalate

Escalate to the **Eventing team** (SEV2, through the incident tool) if:
- platform-wide p95 delivery latency is above **60 seconds**, or
- several unrelated merchants report missing events in the same hour.

Check the internal status dashboard first. If an incident is already open, link the ticket to it instead of opening a new one.
