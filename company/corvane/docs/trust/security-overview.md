---
id: security-overview
title: Security Overview
category: trust
audience: public
path: /security
last_updated: 2026-03-10
---
# Security Overview

## Certifications

- **PCI DSS Level 1 Service Provider**, assessed every year by an independent Qualified Security Assessor. Customers can download Corvane's Attestation of Compliance (AOC) from **Settings → Compliance**.
- **SOC 2 Type II**, covering security, availability, and confidentiality. The report is available under NDA on request.

## Card data

When you use Corvane's hosted payment fields or mobile SDKs, card numbers go directly from the customer's device to Corvane and never touch your servers. This keeps most merchants in the simplest PCI scope (SAQ A).

Card numbers are encrypted with **AES-256** and stored in a separate card vault. Decryption keys are kept in hardware security modules (HSMs), separate from the encrypted data. Corvane employees cannot view full card numbers.

## Encryption in transit

All API and Dashboard traffic uses **TLS 1.2 or later**. TLS 1.0 and 1.1 were turned off on October 1, 2024. Corvane uses HSTS on all domains.

## Account security

- Multi-factor authentication (MFA) is **required** for every Dashboard user. Supported methods: authenticator apps and security keys (WebAuthn). SMS is not supported.
- Role-based access: Administrator, Developer, Analyst, Support Specialist, and View Only roles.
- SAML single sign-on is available on Growth and Enterprise plans.
- Dashboard sessions expire after 12 hours, or after 30 minutes of inactivity for Administrators.

## Infrastructure

- Production runs in two US regions and one EU region (Dublin), with automatic failover within a region.
- Backups are encrypted and tested every quarter.
- Production access requires a hardware security key and an approved access request. All access is logged.

## Responsible disclosure

Report vulnerabilities through Corvane's vulnerability disclosure portal. Corvane pays bug bounty rewards of **up to $20,000** based on severity and responds to new reports within 2 business days. Please don't test against other customers' accounts or run denial-of-service tests.
