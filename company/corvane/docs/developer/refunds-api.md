---
id: refunds-api
title: Refunds API
category: developer
audience: public
path: /docs/api/refunds
last_updated: 2026-02-11
---
# Refunds API

A **Refund** returns all or part of a succeeded payment to the customer.

## Create a refund

`POST /v2/refunds`

| Parameter | Required | Notes |
|---|---|---|
| `payment` | yes | The payment ID (`pay_...`). |
| `amount` | no | Minor units. Omit for a full refund of the remaining amount. |
| `reason` | no | `duplicate`, `fraudulent`, or `requested_by_customer`. |
| `metadata` | no | Same limits as payments. |

## Rules and limits

- **Time limit:** card payments can be refunded up to **180 days** after the payment succeeded. ACH payments can be refunded up to **90 days** after.
- **Partial refunds:** you can issue up to **10 partial refunds** per payment, as long as the total doesn't exceed the captured amount.
- **Fees:** Corvane does not return the original processing fee when you refund a payment. There is no extra fee for issuing a refund.
- **Disputed payments:** you can't refund a payment that has an open dispute. Respond to the dispute instead.
- **Balance:** refunds are taken from your available balance. If your balance is too low, the refund stays `pending` until funds are available, for up to 30 days, and then fails.

## Statuses

`pending` → `succeeded`, or `failed` / `canceled`. A refund can be canceled only while it is `pending`, through `POST /v2/refunds/{id}/cancel`.

## When does the customer see the money?

- Cards: usually **5–10 business days** after the refund succeeds, depending on the customer's bank.
- ACH: up to **7 business days**.

Each refund includes `destination_details.reference` (the acquirer reference number, ARN) once it is available, which customers can give to their bank to trace the refund.

## Webhooks

`refund.created`, `refund.updated`, `refund.failed`.
