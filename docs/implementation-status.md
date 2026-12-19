# Phases 2–5 implementation status

## Delivered in this branch

- Safaricom Daraja OAuth/STK client, strict callbacks, status query, provider event hashes, duplicate prevention, exact-amount validation, and transactionally authoritative fee/repayment confirmation.
- Borrower payment status/tracking UI and real repayment prompt initiation.
- Staff Auth gate, role mapping, provisioning/status endpoints, permission groups, audit logging, and bearer-authenticated admin reads/actions.
- Finance-only controlled disbursement/repayment reconciliation, repayment allocation, loan closure, and compensating ledger reversal support.
- New backend unit/integration coverage plus the complete implementation and migration-impact documents.

## Not claimed as live-provider proof

- No Daraja live/sandbox request was made during this run; credentials and a reachable callback were not supplied.
- No production Supabase migration was applied.
- SMS/email delivery is an interface only until a real provider is configured.
- B2C disbursement automation is deliberately not faked: the current schema and supplied configuration do not provide a safe provider-attempt/result lifecycle, so finance-controlled manual reconciliation is the active path.
- Risk, KYC, reporting, and settings projections are explicitly marked unavailable because no live source tables were found.

## Release gates still required

1. Run the Daraja sandbox smoke matrix with approved non-production credentials.
2. Run PostgreSQL concurrency/transaction tests against a disposable Supabase branch.
3. Review and approve the append-only ledger proposal, then apply it through the migration pipeline if accepted.
4. Configure edge callback IP allowlisting, alerts, backup/restore verification, and staff branch protections.
