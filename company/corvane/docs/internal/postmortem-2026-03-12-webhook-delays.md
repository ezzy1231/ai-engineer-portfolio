---
id: postmortem-2026-03-12-webhook-delays
title: Postmortem - Webhook Delivery Delays, March 12, 2026 (Internal)
category: internal
audience: internal
path: /internal/postmortems/2026-03-12
last_updated: 2026-03-19
---
# Postmortem: Webhook Delivery Delays (March 12, 2026)

**Severity:** SEV2 · **Duration:** 2 hours 47 minutes (14:05–16:52 UTC) · **Incident commander:** R. Haddad

## Summary

After a planned upgrade of the event-streaming cluster, about **18%** of webhook events were delivered late, by up to **41 minutes**. No events were lost and no events were delivered twice because of the incident. API requests and payments were not affected.

## Timeline (UTC)

- 13:50: Event-streaming cluster upgrade begins (planned, announced change).
- 14:05: Partition rebalancing stalls on 6 of 48 partitions. Delivery workers for those partitions stop consuming.
- 14:22: Alert fires: p95 delivery latency above 60 seconds. Eventing on-call paged.
- 14:40: SEV2 declared. Status page updated.
- 15:35: Root cause identified: the new broker version changed the default rebalance timeout, so stalled consumers were never removed from the group.
- 16:10: Rebalance timeout restored; consumers restarted. Backlog starts draining.
- 16:52: Backlog cleared; latency back to normal. Incident resolved.

## Root cause

The broker upgrade changed a default timeout. Our consumer configuration relied on the old default instead of setting it explicitly.

## What went well

- Retries and durable storage meant no events were lost.
- The latency alert fired within 17 minutes.

## What went wrong

- The upgrade runbook didn't include checking consumer lag on every partition.
- It took 55 minutes from SEV2 declaration to root cause.
- Two Enterprise TAMs learned about the incident from customers before Support told them.

## Action items

| Action | Owner | Due |
|---|---|---|
| Set all consumer timeouts explicitly in config | Eventing | 2026-03-26 (done) |
| Add per-partition lag check to the upgrade runbook | Eventing | 2026-04-02 (done) |
| Alert at p95 latency above 30 seconds (was 60) | SRE | 2026-04-09 |
| Auto-notify TAMs when a SEV2 affects Enterprise accounts | Support Ops | 2026-04-30 |
