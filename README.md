# STILLWORK / Studio — retail storefront and local order lifecycle
**Independent design and engineering case study | fictional workspace objects | local and hosted demos**

**[Open the verified live backend demo](https://stillwork-ecommerce.onrender.com/)**

The free host can take time to wake up. No real purchases, payments, delivery or personal details are accepted; each visitor gets a separate synthetic workspace.

A small studio retailer needs a distinctive shopping experience, an accurate variant inventory and a reliable way to review and fulfill orders. This project is a full redesign of an earlier static demo: original studio-rendered assets, an editorial product story, actionable collection browsing, cart, explicit fictional order confirmation, server-calculated pricing, transactional stock, durable order records and a compact operations console.

![Actual working desktop storefront](screenshots/Stillwork-V3-Hero.png)

## Hosted fictional backend preview

The [live Render Free demo](https://stillwork-ecommerce.onrender.com/) uses the same tested Python/SQLite transaction functions with isolated visitor workspaces. A first request after inactivity may need extra time to wake the service. Demo records are ephemeral and can reset when the service sleeps, restarts or the visitor resets the workspace; never enter personal information. A live HTTPS smoke test on December 28, 2026 verified synthetic checkout, inventory decrement and cancellation/restock, two-visitor isolation, secure session cookies and CSRF enforcement. It is not a real store, shared admin or live payment service. See [HOSTED_DEMO.md](HOSTED_DEMO.md) for deployment and scope.

## Run on your computer
Python 3.10+; standard library only. Open a terminal in the project folder, then:
```sh
python server.py --port 8000
```
Visit **http://127.0.0.1:8000**. Do not double-click index.html: V3 uses a local API. Open the order console using the link on the top bar or http://127.0.0.1:8000/ops.html. The server binds only to loopback. Stop with Ctrl+C; reopening preserves data.

For a fresh demonstration without altering existing records:
```sh
python server.py --port 8000 --db data/second-demo.sqlite3
```
No dependencies, internet, API keys, provider accounts, customer info, real payments or delivery services required. The SQLite file is created on first run; no live state or real data is bundled.

## Demonstration workflow
1. Browse or filter eight workspace objects, select one of 16 fictional finishes, check current stock, add to bag. Search product/finish, sort by price/name, filter available stock.
2. View exact integer-cent USD subtotal and demo shipping ($8.95 below $100; free at $100). Tax intentionally excluded for fictional demo.
3. Review and explicitly confirm a **fictional local order**. No fields for names, addresses, cards, accounts or messages. Server independently calculates amount and checks stock in a SQLite transaction. Confirmation persists a local receipt and reduces inventory. If a response is lost, retry with the same stored request key; the server returns the original receipt rather than duplicating it. Stock changes from another tab result in a clear conflict and refreshed bag.
4. In the local operations console, inspect order statuses and remaining variant inventory, start packing, mark completed, or cancel a pending/packing demo order with confirmation. Cancellation restores reserved local stock exactly once; completed/cancelled orders are terminal. Manual supplier replenishment, stock adjustments and actual fulfillment are outside the demo scope.

## Design and accessibility
An editorial, print-inspired identity distinct from V1/V2: full-bleed campaign with studio scene and warm olive/bronze typography, deliberate hierarchy, numbered material/form notes, product-led cards and quiet microinteractions. Product photographs are original **3D concept renders**, not photographs of physical stock. See ASSETS.md. Responsive desktop/mobile layout; visible focus, native dialogs, labelled inputs, semantic buttons, reduced-motion preference and measured small-text contrast. Quantity updates retain meaningful keyboard focus at stock bounds, multi-line removal, last item and dialog closing. Targeted browser checks do not constitute a complete WCAG certification or screen-reader audit.

## Technical model
- Frontend: HTML, CSS, JavaScript modules; local cart and retry key persisted in browser storage.
- Backend: Python stdlib HTTP server, local SQLite inventory/orders/order_lines, integer-cent canonical prices, input validation, transaction with conditional stock decrement and rollback, unique idempotency key, status transition validation and persisted receipts.
- API and exact request/response formats: [API.md](API.md). Reproducible original 3D geometry/material assets: [ASSETS.md](ASSETS.md).
- Local request origin/host guard, static path allowlist, bounded JSON body/HTTP socket timeout, strict request framing, no external requests.

This is not a deployed commerce application. No auth, TLS, payment, taxes, delivery, customer accounts or production security/availability claims. Do not expose publicly; real rollout requires authentication, authorization, privacy/compliance, secure payment/fulfillment services, backups, monitoring, accessibility and security review.

## Verification (optional development tools)
```sh
python -m unittest discover -s tests -p "test*.py" -v
# npm test or directly:
node --test tests/core.test.js
npm test
# Optional browser QA, Python Playwright and Chromium needed:
python -m pip install playwright
python -m playwright install chromium
python tests/browser_qa.py --capture
```
Use Node 18+ for the pure JS tests; optionally set CHROMIUM_PATH to a local Chromium binary. Browser test launches the actual backend against a temporary database. Independent repository QA passed **17 backend HTTP/SQLite tests and 9 JS unit tests** (26 total). The supplied author reports 41 actual desktop/mobile Chromium checks covering server order, retry, stock conflict, persistence, keyboard, operations, visual assets, no overflow/errors/remote requests. All 56 sampled text contrasts met 4.5:1 (minimum 5.21:1); all 17 original 3D renders decoded in Chromium. Supplied author reported these browser/contrast results; output logs are excluded from the clean repository for privacy and the review did not independently rerun the browser workflows. See QA.md. No native screen-reader or physical-device test claim.

## Actual screenshot tour
- [Desktop collection](screenshots/Stillwork-V3-Desktop.png), [mobile](screenshots/Stillwork-V3-Mobile.png)
- [Object detail](screenshots/Stillwork-V3-Product.png), [cart](screenshots/Stillwork-V3-Cart.png), [mobile cart](screenshots/Stillwork-V3-Mobile-Cart.png)
- [Explicit confirmation](screenshots/Stillwork-V3-Checkout.png), [recorded order](screenshots/Stillwork-V3-Order.png), [order and inventory console](screenshots/Stillwork-V3-Operations.png)
- [Keyboard focus after final cart item removal](screenshots/Stillwork-V3-Keyboard-Empty.png)

## Portfolio description (honest service-facing copy)
Designed and implemented an independent fictional design-studio storefront with original 3D product visuals and a responsive editorial layout. Built an end-to-end local commerce workflow with validated cart, explicit demo order confirmation, server-authoritative cents and inventory, SQLite transaction/idempotency controls and order lifecycle console. Tested actual browser workflows, race conditions, failure recovery, keyboard navigation and responsive contrast. Demonstrates front-end design plus backend business workflow engineering; no client project, live revenue, publication or measured conversion claims.

**Skills:** UI/UX design, responsive HTML/CSS, JavaScript, accessibility checks, original procedural 3D product art, Python HTTP APIs, SQLite schema and transactions, backend validation, idempotency, inventory/fulfillment workflows, exact currency arithmetic, browser and API testing, technical documentation.
