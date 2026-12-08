---
id: testing
title: Testing
category: developer
audience: public
path: /docs/testing
last_updated: 2026-02-25
---
# Testing

Use your **test mode** keys (`cvn_test_`) to simulate payments without moving money. Real card numbers are rejected in test mode.

## Test card tokens

| Token | Result |
|---|---|
| `tok_visa` | Succeeds |
| `tok_mastercard` | Succeeds |
| `tok_amex` | Succeeds |
| `tok_card_declined` | Declined with `decline_code=generic_decline` |
| `tok_insufficient_funds` | Declined with `decline_code=insufficient_funds` |
| `tok_expired_card` | Fails with `expired_card` |
| `tok_3ds_required` | Requires 3-D Secure (`requires_action`) |
| `tok_risk_highest` | Blocked by Radar (risk score 95) |
| `tok_dispute_fraudulent` | Succeeds, then a `fraudulent` dispute opens after about 1 minute |

## Test bank accounts (ACH)

| Routing number | Account number | Result |
|---|---|---|
| `021000099` | `000123456789` | Succeeds |
| `021000099` | `000111111116` | Fails with return code R01 (insufficient funds) |
| `021000099` | `000222222227` | Fails with return code R03 (no account) |

ACH test payments move to `succeeded` after about 2 minutes instead of days.

## Test clocks

Use **test clocks** (`POST /v2/test_helpers/test_clocks`) to simulate time passing, for example to see a manual-capture authorization expire after 7 days, or to test weekly payout schedules.

## Webhooks locally

Use the Corvane CLI to forward events to your local server:

```bash
corvane listen --forward-to localhost:8000/webhooks
corvane trigger payment.succeeded
```

The CLI prints a temporary `whsec_` signing secret for local verification.
