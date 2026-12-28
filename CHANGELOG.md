# V3 — professional studio redesign
- Separate V3; V1 and V2 unchanged. Product-led art direction, original physically rendered studio concept campaign and individual finish visuals, redesigned editorial identity, responsive retail layout and controls.
- Replaced static-only checkout preview with real **local fictional** order persistence. Server computes canonical cents; inventory decrements and writes occur atomically with rollback; idempotency prevents duplicate deductions; concurrent stock conflicts explicitly rejected. No real commerce.
- Added local order/stock console with legal status transitions and one-time restock on cancellation.
- Retained and extended V2 quantity/empty-dialog keyboard focus and normal text contrast; reduced-motion support, operational labels; actual desktop/mobile screenshots.
- Backend, pure logic, browser and fresh-archive tests included with logs. No production deployment, real customer data, native assistive-technology certification or client claims.
