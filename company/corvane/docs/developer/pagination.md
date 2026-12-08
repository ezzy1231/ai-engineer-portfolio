---
id: pagination
title: Pagination
category: developer
audience: public
path: /docs/pagination
last_updated: 2025-06-30
---
# Pagination

All list endpoints (`GET /v2/payments`, `GET /v2/refunds`, `GET /v2/events`, ...) use cursor-based pagination.

| Parameter | Description |
|---|---|
| `limit` | Number of objects, 1–100. Default **10**. |
| `starting_after` | An object ID. Returns the page after this object. |
| `ending_before` | An object ID. Returns the page before this object. |

Lists are returned newest first. The response includes `has_more`:

```json
{ "object": "list", "data": [ ... ], "has_more": true, "url": "/v2/payments" }
```

To get the next page, pass the last object's ID as `starting_after`. The official SDKs provide auto-pagination (`auto_paging_iter()` in Python, `for await` in Node.js).

## Search

Search endpoints (`GET /v2/payments/search?query=...`) use a `page` token instead of object IDs and return `next_page`. Search results can lag behind writes by up to **1 minute**, so don't use search right after creating an object. Search is limited to 20 requests per second.
