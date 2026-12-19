# Phases 2–5 changelog

## Added

- Server-authoritative Safaricom STK Push lifecycle with replay-safe callbacks and status query.
- Borrower fee/repayment payment requests and provider-state UI.
- Staff Auth/RBAC enforcement, finance-only reconciliation endpoints, staff provisioning/status controls, and authenticated admin views.
- Immutable-style ledger reversal service, notification delivery boundary, migration proposal, tests, documentation, and release guide.

## Security notes

- No client role claims are trusted.
- No payment is confirmed from a client button or provider request acceptance.
- Callback payloads are hashed rather than retained, and invalid/mismatched callbacks cannot advance the lending state machine.
- Production callbacks fail closed until source allowlisting is configured.
