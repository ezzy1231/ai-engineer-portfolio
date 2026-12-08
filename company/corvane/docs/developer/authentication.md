---
id: authentication
title: Authentication and API Keys
category: developer
audience: public
path: /docs/authentication
last_updated: 2026-04-08
---
# Authentication and API Keys

Corvane authenticates API requests with secret API keys sent through HTTP Basic auth (the key is the username, the password is empty) or as a bearer token:

```
Authorization: Bearer cvn_live_51Hx...
```

Requests without a valid key return `401` with error type `authentication_error`. All requests must use HTTPS. Plain HTTP requests are rejected.

## Key types

| Key | Prefix | Where to use it | Permissions |
|---|---|---|---|
| Secret key | `cvn_test_` / `cvn_live_` | Your server only | Full access to the account |
| Publishable key | `cvn_pk_test_` / `cvn_pk_live_` | Browser or mobile app | Can only tokenize payment details |
| Restricted key | `cvn_rk_test_` / `cvn_rk_live_` | Internal services, third-party tools | Only the resources and permissions you choose |

Never put a secret key in client-side code, mobile apps, or source control. If a secret key leaks, roll it immediately.

## Restricted keys

Restricted keys follow least privilege. For each resource (Payments, Refunds, Payouts, Customers, Webhooks, Connect accounts) you pick **None**, **Read**, or **Write**. A request outside the key's permissions returns `403` with code `insufficient_permissions`.

An account can have up to **50 restricted keys** per mode.

## Rolling (rotating) keys

In **Developers → API keys → Roll key** you can generate a new secret key. You choose when the old key expires:

- Now
- In 1 hour
- In 24 hours (default)
- In 7 days

During the overlap both keys work, so you can deploy the new key without downtime. Corvane recommends rolling live secret keys at least every 90 days.

## Connect platforms

Platforms using Corvane Connect make requests on behalf of a sub-merchant by sending the `Corvane-Account` header with the connected account ID (`acct_...`). Standard connected accounts can also be connected through OAuth. See Corvane Connect.

## IP allowlisting

Enterprise accounts can restrict live secret keys to an allowlist of up to 100 IP ranges (CIDR notation). Requests from other IPs return `403` with code `ip_not_allowed`.
