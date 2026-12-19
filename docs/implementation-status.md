# Phases 2–5 implementation status

## Delivered in this branch

- Safaricom Daraja OAuth/STK client, strict callbacks, status query, provider event hashes, duplicate prevention, exact-amount validation, and transactionally authoritative fee/repayment confirmation.
- Borrower payment status/tracking UI and real repayment prompt initiation.
- Staff Auth gate, role mapping, provisioning/status endpoints, permission groups, audit logging, and bearer-authenticated admin reads/actions.
- Finance-only controlled disbursement/repayment reconciliation, repayment allocation, loan closure, and compensating ledger reversal support.
- Safaricom B2C manual finance/admin request/callback orchestration based on the supplied Postman collection, with provider-attempt persistence and exact-amount/replay checks. No automated approval, scheduled payout or callback-triggered payout exists. The financial-integrity and B2C provider-attempt migrations are applied to the linked Supabase project; the B2C admin flag remains disabled.
- New backend unit/integration coverage plus the complete implementation and migration-impact documents.

## Not claimed as live-provider proof

- The sandbox OAuth handshake succeeded without exposing the token; no STK payment or B2C payout request was sent during this run. Configured credentials still require a safe staging smoke test and reachable callbacks.
- Supabase production migration versions `20261219000500` and `20261219000600` were applied and verified against the live schema. Earlier hosted migrations were reconciled by schema/history comparison and were not replayed.
- SMS/email delivery is an interface only until a real provider is configured.
- Manual B2C disbursement support is implemented in code but remains disabled by default until the callback lifecycle is proven and the deployment configuration is complete. Automatic disbursement is explicitly out of scope.
- Risk, KYC, reporting, and settings projections are explicitly marked unavailable because no live source tables were found.

## Release gates still required

1. Run the Daraja sandbox smoke matrix with approved non-production credentials.
2. Run PostgreSQL concurrency/transaction tests against a disposable Supabase branch.
3. Run the Daraja sandbox smoke matrix, including duplicate/replay/recovery cases, against the deployed callback endpoints.
4. Configure edge callback IP allowlisting, alerts, backup/restore verification, and staff branch protections.
