---
id: disputes
title: Disputes and Chargebacks
category: product
audience: public
path: /docs/disputes
last_updated: 2026-02-18
---
# Disputes and Chargebacks

A **dispute** (also called a chargeback) happens when a cardholder asks their bank to reverse a payment.

## What happens when a dispute opens

1. Corvane sends the `dispute.created` webhook and emails the account owners.
2. The disputed amount plus the **$15 dispute fee** is withdrawn from your balance immediately.
3. The payment can no longer be refunded.

## Responding

You have **9 calendar days** from `dispute.created` to submit evidence in the Dashboard or with `POST /v2/disputes/{id}/evidence`. Card networks give Corvane a longer deadline, but Corvane needs time to review and format your evidence before sending it.

- You can submit evidence **only once**. Submit everything together.
- Helpful evidence: receipts, shipping tracking with delivery confirmation, customer communication, refund policy shown at checkout, login or IP records for digital goods.
- If you don't respond in time, the dispute is automatically lost.
- You can accept a dispute with `POST /v2/disputes/{id}/close`. Accepting means you lose it.

## Outcomes

- **Won**: the disputed amount and the $15 fee are returned to your balance.
- **Lost**: the amount and fee are not returned.

Card networks usually decide within **60–75 days** after evidence is submitted.

## Dispute reasons

`fraudulent`, `product_not_received`, `product_unacceptable`, `duplicate`, `subscription_canceled`, `credit_not_processed`, `general`.

## Dispute rate monitoring

If your dispute rate goes above **0.75%** of card payments in a month, Corvane contacts you with a remediation plan. Above **1.5%** for two consecutive months, Corvane may hold payouts or close the account, as the card networks require.

## Inquiries

Some issuers open an **inquiry** before a formal dispute. Inquiries have no fee and no funds are withdrawn. Respond to them like disputes. Refunding during an inquiry usually prevents a dispute.
