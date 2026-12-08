---
id: webhooks
title: Webhooks
category: developer
audience: public
path: /docs/webhooks
last_updated: 2026-03-28
---
# Webhooks

Corvane sends **events** to your webhook endpoints when something happens in your account: a payment succeeds, a refund fails, a dispute opens, a payout arrives.

## Add an endpoint

In **Developers → Webhooks**, or with `POST /v2/webhook_endpoints`. Choose the event types to receive. An account can have up to **16 webhook endpoints** per mode. Endpoints must use HTTPS with a valid TLS certificate (TLS 1.2 or later).

## Common event types

| Event | When |
|---|---|
| `payment.succeeded` | A payment finished successfully. |
| `payment.failed` | A payment attempt failed. |
| `payment.requires_action` | The customer must authenticate. |
| `refund.created` / `refund.failed` | A refund was created / failed. |
| `dispute.created` | A customer disputed a payment. |
| `dispute.closed` | A dispute was won, lost, or accepted. |
| `payout.paid` / `payout.failed` | A payout arrived / failed. |
| `account.updated` | A Connect account changed (for example, verification status). |

## Verify signatures

Every event includes the `Corvane-Signature` header:

```
Corvane-Signature: t=1767225600,v1=5257a869e7ecebeda32affa62cdca3fa51cad7e77a0e56ff536d0ce8e108d8bd
```

To verify it:

1. Take `t` (timestamp) and `v1` (signature) from the header.
2. Build the signed payload: `{t}.{raw_request_body}`.
3. Compute HMAC-SHA256 of the signed payload with your endpoint's signing secret (starts with `whsec_`).
4. Compare with `v1` using a constant-time comparison.
5. Reject the event if `t` is more than **5 minutes** from your server's current time. This protects against replay attacks.

Use the **raw** request body. Parsing and re-serializing JSON changes the bytes and breaks the signature. This is the most common cause of verification failures. The official SDKs include `Webhook.construct_event()` helpers that do all of this.

## Respond quickly

Return any `2xx` status within **10 seconds**. Do slow work (sending emails, updating other systems) after you respond, for example in a background job. A timeout counts as a failed delivery.

## Retries

If delivery fails, Corvane retries with exponential backoff for up to **3 days** in live mode (maximum **16 attempts**). In test mode, Corvane retries 3 times over a few hours.

If an endpoint keeps failing for 3 days, Corvane **disables** it and emails the account owners. Re-enable it in the Dashboard. You can replay missed events from the Dashboard or fetch them with `GET /v2/events`.

## Event retention

Events can be retrieved through `GET /v2/events` for **30 days**.

## Delivery guarantees

- Events can arrive **more than once**. Make your handler idempotent by recording processed `event.id` values.
- Events can arrive **out of order**. Don't assume `payment.succeeded` arrives before `refund.created`; fetch the latest object state if order matters.
