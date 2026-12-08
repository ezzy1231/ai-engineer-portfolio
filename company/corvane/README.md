# Corvane Payments (fictional company)

> **Corvane Payments is a fictional company created for this portfolio.** Every document, person,
> number, and policy in this folder is synthetic and was written to be realistic enough to test
> retrieval systems. It is not affiliated with any real company.

**Corvane** sells payments infrastructure to software platforms: a REST API for card and ACH
payments, refunds, payouts, and "Corvane Connect" for platforms that onboard their own sub-merchants.

| | |
|---|---|
| Founded | 2019, Austin, Texas |
| Employees | ~420 |
| Customers | ~6,800 platforms and merchants in 14 countries |
| Products | Payments API, Refunds, Payouts, Corvane Connect, Disputes, Radar Risk Scoring |

## Corpus layout

| Folder | Audience | What's inside |
|---|---|---|
| `docs/developer/` | Public | API reference and guides (auth, payments, refunds, webhooks, errors, limits, SDKs, versioning) |
| `docs/product/` | Public | Pricing, SLA, disputes, supported countries, changelog |
| `docs/trust/` | Public | Security, data retention, KYC, acceptable use |
| `docs/internal/` | Internal | Support runbooks, escalation policy, incident postmortems |
| `docs/company/` | Public | About Corvane |
| `data/corvane.db` | Internal | SQLite: plans, merchants, payouts, incidents (built by `build_db.py`) |

The corpus intentionally includes realistic retrieval traps: a **superseded rate limit** that appears
in the changelog, **similar numbers in different contexts** (e.g. 7-day capture window vs 9-day dispute
deadline), **public vs internal** versions of the same topic, and facts that need **two documents** to answer.
