# Local demonstration API and data model

Python 3.10+ standard library only; no account, external API, payment or delivery service. Run from the project folder:

```sh
python server.py --port 8000
```

Then open http://127.0.0.1:8000. The server always binds to IPv4 loopback (127.0.0.1); do not deploy it to the public internet. Default persistent database: `data/stillwork.sqlite3` (created on first run). For an independent empty demo use a **new** file path, e.g. `--db ./data/my-demo.sqlite3`. Restarting preserves the current orders and remaining stock. No actual customer data is accepted.

## Routes

| Route | Request | Response |
|---|---|---|
| GET /api/catalog | None | `{products, freeShipping:10000, shipping:895, currency:"USD"}`; canonical product catalog and current variant stock |
| POST /api/orders | JSON with exactly `{key,items,confirmed:true}` | HTTP 201 `{order,replayed:false}` when created; HTTP 200 with `replayed:true` for a matching retry |
| GET /api/orders | None | `{orders:[order,...]}` sorted newest first |
| POST /api/orders/{id}/status | JSON `{"status":"packing"}` | `{order}`; updates local demo fulfillment |

Example order body (all fields required, no extras):

```json
{
  "key": "unique-demo-request-001",
  "items": [{"productId":"arc-lamp","variantId":"sage","quantity":1}],
  "confirmed": true
}
```

Request key: 8–128 ASCII letters, digits, hyphens, underscores; keep the same unique key and same item lines for retries after a timeout, rather than initiating another order. Quantity is a whole number 1–100; each product/variant appears once. The server accepts only known catalog items and computes every amount itself; client-supplied price, tax, total, personal data, or additional keys are rejected. Matching retry fingerprints are independent of line ordering.

Receipt fields: `id`, `key`, `status`, `createdAt` (UTC ISO timestamp), `items` (each with `productId`, `variantId`, `productName`, `variantName`, `quantity`, `unitPrice`, `lineTotal`), `subtotal`, `shipping`, `total`, `currency`. All amount fields are integer USD cents; shipping is 895 cents below a subtotal of 10,000 cents and zero thereafter. No tax is calculated because the workflow is fictional.

Error format: `{"error":"human-readable message","code":"machine_code"}`. Invalid/extra fields, malformed JSON, missing confirmation, or invalid quantities receive 400; a changed stock quantity, reused request key with different item lines, or invalid lifecycle transition receives 409; busy database returns 503 and can be retried with the same key.

## State and integrity

- `inventory(product_id, variant_id, stock)`: compound primary key; nonnegative integer stock. Seeded from the authored fictional catalog only if missing.
- `orders(id, request_key, fingerprint, status, created_at, subtotal, shipping, total)`: unique request key, SHA-256 fingerprint of canonical item set, status check constraint, immutable stored receipt amounts.
- `order_lines(order_id, product_id, variant_id, product_name, variant_name, quantity, unit_price)`: foreign key to order, compound line key, positive quantities, cents.

SQLite WAL mode; a `BEGIN IMMEDIATE` transaction contains validation against available stock, conditional deductions, order and item writes. Any failed line rolls back the entire order. The same request key and lines return the existing receipt, including after restart or cancellation, without another deduction. Different lines under the same key conflict. Legal lifecycle: pending → packing → completed; pending or packing → cancelled. Cancellation restores its reserved quantities in the same transaction exactly once. Completed/cancelled states are terminal (repeating the same status is harmless).

## Safety and limitations

The same-origin local server checks Host and Origin, accepts JSON POSTs only, limits body size, uses parameterized SQL, explicitly serves public frontend file paths and permitted assets only, and does not serve the database/source/tests. No authentication: anyone who already has access to the local loopback port may use the demo or local operations view. This is a portfolio demonstration, **not** secure production commerce. Real rollout would need authentication/authorization, TLS, CSRF strategy, monitoring, backups, privacy/compliance review, accessibility/audit testing and real commerce integration. Do not enter or connect real customer, payment, or shipping information.

## Reproducible verification

```sh
python -m unittest discover -s tests -p test_server.py -v
```

17 real HTTP/SQLite tests use temporary databases and local random ports (14 original, three independent review regressions). They cover baseline catalog, exact cents and shipping boundary, invalid/tampered/personal fields, confirmation, all-or-nothing stock mutation, duplicate-line rejection, retries/conflicts, two concurrent distinct requests competing for stock, concurrent same-key requests, terminal statuses, cancellation restock-once, restart persistence, local-only guards, private-file protection, malformed JSON and framing, concurrent cancellation restoring stock exactly once followed by resale, and admin no-payment/cross-origin guards. No external service or persistent demo state is required.
