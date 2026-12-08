---
id: kyc-onboarding
title: KYC and Onboarding Requirements
category: trust
audience: public
path: /docs/kyc
last_updated: 2026-04-15
---
# KYC and Onboarding Requirements

Financial regulations require Corvane to verify every business before it can accept payments and receive payouts ("Know Your Customer", KYC).

## What we collect (United States)

**Business**
- Legal business name and DBA
- Employer Identification Number (EIN), or SSN for sole proprietors
- Business address (no PO boxes)
- Website or product description
- Industry (merchant category)

**Representative** (someone with significant control, such as the CEO or CFO)
- Full name, date of birth, home address
- Last 4 digits of SSN. If automatic verification fails, the full SSN or a government ID photo is required.

**Beneficial owners**
- Everyone who owns **25% or more** of the business, with the same details as the representative.

Other countries collect equivalent information, such as company registration number and director details.

## When verification is required

You can start accepting payments right away with basic information. Full verification must be completed by whichever comes first:

- **30 days** after your first successful payment, or
- **$5,000** in total processed volume.

If verification isn't completed by then, **payouts are paused** until it is. Payments can still be accepted for another 14 days, after which payments are also paused.

## Review time

Most accounts are verified automatically within minutes. Accounts that need manual review are usually reviewed within **2 business days**.

## Connect platforms

For Standard and Express accounts, Corvane collects verification details through hosted onboarding. For Custom accounts, the platform collects them and sends them through the API. Watch `requirements.currently_due` and `requirements.past_due` on the account object.
