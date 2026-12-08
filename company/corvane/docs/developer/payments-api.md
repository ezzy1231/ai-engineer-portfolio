---
id: payments-api
title: Payments API
category: developer
audience: public
path: /docs/api/payments
last_updated: 2026-05-20
---
# Payments API

A **Payment** represents one attempt to collect money from a customer. It moves through a set of statuses from creation to completion.

## Create a payment

`POST /v2/payments`

| Parameter | Type | Required | Notes |
|---|---|---|---|
| `amount` | integer | yes | Minor units. Minimum $0.50 USD or equivalent. Maximum $999,999.99 per payment. |
| `currency` | string | yes | Three-letter ISO code, lowercase. |
| `payment_method` | string | no | A token (`tok_...`) or saved payment method (`pm_...`). |
| `confirm` | boolean | no | If `true`, Corvane attempts the payment immediately. |
| `capture_method` | string | no | `automatic` (default) or `manual`. |
| `customer` | string | no | Customer ID (`cus_...`). |
| `metadata` | object | no | Up to 50 keys; keys ≤ 40 characters, values ≤ 500 characters. |
| `application_fee_amount` | integer | no | Connect only: the platform's fee. |
| `statement_descriptor_suffix` | string | no | Up to 22 characters total descriptor length. |

## Statuses

| Status | Meaning |
|---|---|
| `requires_payment_method` | No payment method yet, or the last attempt failed. |
| `requires_confirmation` | Ready, waiting for `confirm`. |
| `requires_action` | Customer must complete an action, usually 3-D Secure authentication. |
| `processing` | In progress. ACH debits stay here for up to 4 business days. |
| `requires_capture` | Authorized and waiting for capture (manual capture only). |
| `succeeded` | Funds collected. |
| `canceled` | Canceled by you or expired. |

## Authorize now, capture later

Set `capture_method=manual` to place a hold on the card and capture later with `POST /v2/payments/{id}/capture`.

- You must capture within **7 days** of authorization. After 7 days the authorization expires and the payment is automatically canceled.
- You can capture less than the authorized amount (for example, after removing an item). The rest of the hold is released.
- You can capture only once per payment.

Manual capture is available for card payments only, not ACH.

## Cancel a payment

`POST /v2/payments/{id}/cancel` cancels a payment in `requires_payment_method`, `requires_confirmation`, `requires_action`, or `requires_capture`. A `succeeded` payment can't be canceled: create a refund instead.

## Risk score

Every card payment includes `risk.score` (0–99) and `risk.level` (`normal`, `elevated`, `highest`) from Radar Risk Scoring. Payments scored `highest` (score 85 or above) are blocked by default; you can change this in Radar rules.

## Retrieve and list

- `GET /v2/payments/{id}`
- `GET /v2/payments` (cursor pagination, see Pagination)
