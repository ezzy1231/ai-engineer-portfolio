---
id: connect-platforms
title: Corvane Connect for Platforms
category: developer
audience: public
path: /docs/connect
last_updated: 2026-03-03
---
# Corvane Connect for Platforms

Corvane Connect lets software platforms and marketplaces accept payments on behalf of their users (**connected accounts**) and pay them out.

## Account types

| | Standard | Express | Custom |
|---|---|---|---|
| Onboarding UI | Corvane-hosted, full Dashboard | Corvane-hosted, light Dashboard | Built by the platform |
| Who handles KYC collection | Corvane | Corvane | Platform (through the API) |
| Who is liable for negative balances and fraud losses | Connected account | **Platform** | **Platform** |
| Connect fee | Free | $2 per monthly active account | $2 per monthly active account |
| Connect through | OAuth | Account Links | API |

A **monthly active account** is a connected account that received at least one payout in the calendar month.

## Platform fees

Charge your own fee per payment with `application_fee_amount`. The fee goes to the platform balance, and the rest goes to the connected account. The platform can't take an application fee larger than the payment amount minus Corvane's processing fee.

## Making requests for a connected account

Send the `Corvane-Account: acct_...` header. These requests count toward the **platform's** rate limit.

## Onboarding and verification

Connected accounts must complete verification before they can receive payouts. Listen for `account.updated` and check `requirements.currently_due`. If requirements are past due, payouts to the connected account are paused. See KYC and Onboarding Requirements.

## Connect webhooks

Add a Connect webhook endpoint to receive events from all connected accounts. Each event includes an `account` field with the connected account ID.
