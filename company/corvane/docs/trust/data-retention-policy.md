---
id: data-retention-policy
title: Data Retention Policy
category: trust
audience: public
path: /legal/data-retention
last_updated: 2026-02-01
---
# Data Retention Policy

This policy explains how long Corvane keeps different types of data.

| Data | Retention period | Why |
|---|---|---|
| Transaction records (payments, refunds, payouts, disputes) | **7 years** after the transaction | Financial and tax regulations |
| KYC and verification documents | **5 years** after the account is closed | Anti-money-laundering rules |
| API request logs (searchable in the Dashboard) | **90 days** | Debugging |
| API request logs (archived, available through support) | **13 months** | Security investigations |
| Webhook events (`GET /v2/events`) | **30 days** | Replay and recovery |
| Saved card details (tokenized) | Until you delete the customer or payment method, or **2 years after last use** | Repeat payments |
| Dashboard audit logs | 3 years | Security |
| Support tickets | 3 years after the ticket closes | Service quality |

## Deletion requests

Merchants can delete customers and payment methods through the API (`DELETE /v2/customers/{id}`). Card details are removed from the vault within **30 days**.

Data that Corvane must keep by law, such as transaction records, isn't deleted until the legal retention period ends, even if a deletion request is made. It is restricted so it is used only for legal and compliance purposes.

## Data subject requests (GDPR / CCPA)

Corvane acts as a **processor** for most customer data and as an independent controller for fraud prevention and regulatory data. Merchants should send data subject requests that they receive to Corvane support within 5 business days. Corvane completes its part within **30 days**.

## Data residency

EU and Ireland accounts are stored in the EU region (Dublin). Backups for those accounts stay in the EU.
