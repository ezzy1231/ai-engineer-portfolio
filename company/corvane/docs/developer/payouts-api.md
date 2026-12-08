---
id: payouts-api
title: Payouts
category: developer
audience: public
path: /docs/payouts
last_updated: 2026-04-02
---
# Payouts

A **Payout** moves money from your Corvane balance to your bank account or debit card.

## Payout schedule

By default, Corvane pays out **daily** on a rolling basis. Funds from a payment become available after the settlement period for your country:

| Country | Standard settlement |
|---|---|
| United States | 2 business days (T+2) |
| Canada | 3 business days |
| United Kingdom, EU, Ireland | 3 business days |
| Australia, New Zealand | 3 business days |
| Singapore, Japan, Mexico | 4 business days |

You can switch to **weekly** (choose the weekday) or **monthly** (choose the date 1–28) schedules, or **manual** payouts, in **Settings → Payouts** or with `POST /v2/balance/settings`.

### First payout

The first payout for a new account is sent **7 days** after the first successful payment. This hold lets Corvane complete risk checks. After that, the normal schedule applies.

## Instant Payouts

Eligible accounts in the **United States and Canada** can send funds to a supported debit card within about 30 minutes, 24/7, including weekends and holidays.

- Fee: **1.5%** of the payout amount, minimum **$0.50**.
- Maximum per instant payout: **$10,000** (raised from $5,000 on April 2, 2026).
- Daily instant payout limit: $50,000 per account.
- Create with `POST /v2/payouts` and `method=instant`.

## Minimums

The minimum payout is **$1.00** (or equivalent). Balances below the minimum roll over.

## Statuses

`pending` → `in_transit` → `paid`, or `failed` / `canceled`. If the bank rejects a payout (for example, the account is closed), the payout becomes `failed`, Corvane sends `payout.failed`, and the funds return to your balance, usually within 2–3 business days. Corvane pauses automatic payouts until you update the bank account.

## Negative balances

If refunds or disputes make your balance negative, Corvane may debit your bank account for the amount. For Connect Express and Custom accounts, the **platform** is responsible for negative balances.
