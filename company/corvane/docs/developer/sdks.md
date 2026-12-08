---
id: sdks
title: Official SDKs
category: developer
audience: public
path: /docs/sdks
last_updated: 2026-04-01
---
# Official SDKs

| Language | Package | Current major | Minimum runtime |
|---|---|---|---|
| Python | `corvane` (PyPI) | 5.x | Python 3.9+ |
| Node.js | `@corvane/corvane-node` (npm) | 7.x | Node.js 18+ |
| Go | `github.com/corvane/corvane-go/v4` | v4 | Go 1.21+ |
| Java | `com.corvane:corvane-java` | 6.x | Java 11+ |
| Ruby | `corvane` (RubyGems) | 3.x | Ruby 3.1+ |

All official SDKs:

- automatically retry failed requests (network errors, `409 idempotency_in_progress`, `429`, `5xx`) with exponential backoff. The default is **2 retries**, and you can configure it.
- automatically add idempotency keys to `POST` requests.
- pin the API version they were released with (see API Versioning).
- include webhook signature verification helpers.

## Support policy

Corvane supports the **current and previous** major version of each SDK. Older majors receive no fixes.

- Python SDK **4.x reached end of support on March 31, 2026**. Upgrade to 5.x.
- Node.js SDK 5.x reached end of support on October 31, 2025.

## Python example

```python
import corvane

client = corvane.Client(api_key=os.environ["CORVANE_SECRET_KEY"])
payment = client.payments.create(amount=2500, currency="usd", payment_method="tok_visa", confirm=True)
print(payment.status)
```
