---
id: runbook-payout-delays
title: Runbook - Payout Delays (Internal)
category: internal
audience: internal
path: /internal/runbooks/payout-delays
last_updated: 2026-04-28
---
# Runbook: Payout Delays

**Internal: for Support.**

## Step 1: Find the payout

In Corvane Console, open **Balances → Payouts** and find the payout by ID (`po_...`) or date. Check its status and the `failure_code`, if any.

## Step 2: Common reasons

| Situation | How to spot it | Action |
|---|---|---|
| First payout hold | Account's first payment was less than 7 days ago | Explain the 7-day first payout hold (public policy) |
| Verification incomplete | `requirements.past_due` not empty | Ask the merchant to finish verification in the Dashboard |
| Bank rejected payout | Status `failed`, `failure_code` such as `account_closed`, `no_account`, `invalid_account_number` | Merchant updates bank details; funds return to balance in 2–3 business days |
| Negative balance | Balance below zero after refunds or disputes | Payouts resume when balance is positive |
| Bank holiday | Payout `in_transit` over a holiday | Arrives the next business day |
| Risk review hold | Console banner "Risk review in progress" | **Do not explain the reason.** Say the account is under a routine review and escalate to Risk Ops |
| Manual payouts enabled | Schedule set to `manual` | Merchant must trigger payouts themselves |

## Step 3: Escalate

- Risk review holds longer than **5 business days** → escalate to **Risk Operations**.
- A `paid` payout the merchant says didn't arrive after **5 business days** → ask the merchant for a bank statement, then open a payout trace with the Treasury team. Traces take up to 10 business days.

## Do not

- Promise a payout date while a risk review is open.
- Change a merchant's payout schedule without a written request from an account Administrator.
