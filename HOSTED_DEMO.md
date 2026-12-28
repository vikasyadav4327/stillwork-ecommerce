# Stillwork: real Python backend portfolio preview

A fictional demonstration, not a real store. The hosted variant preserves the original local Python/SQLite backend, cart logic, product renders, and data model. Each anonymous browser visitor gets its own server-side temporary SQLite database populated solely from the authored synthetic catalog. The hosted front end uses actual same-origin HTTP requests and the original transaction functions. The operations console displays and manages only that visitor's synthetic workspace, not shared stock or a production administrator.

## Run and review
From this directory, Python 3.10+ standard library:
```sh
python hosted_server.py --local-test
python -m unittest discover -s tests -p "test*.py" -v
node --test tests/core.test.js
```
Open the printed loopback URL (normally http://127.0.0.1:8081). Choose a fictional product, confirm the demo order, observe exact integer-cent total and reduced stock, use your demo operations console to pack/cancel/restore, and reset your isolated workspace. Reload and same-browser navigation preserve the cookie until inactivity/expiry; independent visitor sessions do not share orders or inventory.

## Render Free deployment preparation (not launched)
- Connect the reviewed repository only after the owner authorizes deployment. Choose **Web Service / Python / Free**, or use the included Render Blueprint.
- Build: `python -m py_compile server.py hosted_server.py`; start: `python hosted_server.py --render`; health check: `/healthz`. Use Free compute only; do not attach a paid disk, database or other paid feature.
- In deployment mode the process binds 0.0.0.0 at Render's PORT. HTTPS terminates at Render; expected Host is configured via RENDER_EXTERNAL_HOSTNAME or an explicitly set DEMO_HOST containing only the public hostname (no scheme/path). Wrong Host, cross-origin API requests and non-HTTPS write origins are rejected.
- The Free instance can sleep after approximately 15 minutes of inactivity; subsequent requests can cold-start and all filesystem state is temporary. This is appropriate only because every record here is explicitly fictional and disposable. Do not promise uptime, durability, real checkout or actual fulfillment. Free service conditions: https://render.com/docs/free ; service configuration: https://render.com/docs/web-services.

## Safety boundaries
- Secure __Host- HttpOnly SameSite=Strict, path-root anonymous cookie in deployment; opaque cryptorandom 256-bit identifier, not a user account or administrator identity; no freeform visitor details, contact, shipping/address or payment fields. Browser-generated UUIDv4 order key.
- Server-side session map and per-session temporary SQLite database; callers cannot choose database filenames or a different session's order ID. Same-origin POST requires exact configured HTTPS Origin and separate cryptographic X-Demo-CSRF token; no CORS. Local-test mode is explicitly HTTP loopback, with separate test-only cookie.
- Session idle expiration 30 minutes, absolute limit two hours; max 50 active workspaces, 20 new per minute, 75 requests/minute per session, global 500 API/minute, max 25 orders/session, 20 simultaneous handler threads, 4096-byte JSON body cap, timeouts. Closed/idle sessions pruned, bounded storage and synthetic reset. Actual deployment restarts clear all volatile data.
- No external calls, payments, messaging or actual fulfillment. Health endpoint only returns a constant status and does not allocate a workspace. No app access logging or analytics; the hosting provider may maintain infrastructure logs.
- Do not use this demonstration for real orders, customer records or production. Real deployment requires authentication/authorization, secure payment and shipping, privacy/legal review, real inventory, durable DB, operational controls, observability, load/accessibility/security testing and explicit client approval. This demo has been locally tested; hosting/network behavior is not confirmed until actual deployed QA.

Original full-stack local workflow: README.md / API.md / server.py; original asset provenance: ASSETS.md. Hosted UI changes are limited to hosted/, and local source/test files remain unchanged.

## Independent hosted review (local, before deployment)

- 23/23 API/SQLite tests (17 original + 6 hosted security/isolation/limits tests) and 9/9 JS unit tests passed. Existing 66 reviewed source files were byte-identical before integration; original transaction functions and tests are unchanged.
- Actual Windows headless Chrome against the documented hosted local-test entry point passed desktop 1440 and mobile 390/320 viewport checks, catalog, product detail, bag, explicit fictional checkout (USD 104.95), actual server receipt, stock decrement, packing, cancellation/restock and workspace reset. No page exceptions or external network requests; 30 real same-origin API calls.
- Separate browser cookie workspace could not view first visitor's orders or mutate a foreign order ID (404). First workspace remained intact when returning to its cookie. API tests also verified HTTPS deployment Origin/Host, Secure HttpOnly SameSite cookie, CSRF, state isolation and rate/order/body limits.
- This is a completed local QA of the hosted adaptation, **not** a verified Render deployment or a production security audit. Public URL, cold start and reverse-proxy behavior require validation after deployment.