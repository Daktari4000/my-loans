# File impact report — Hustler Loans phases 2–5

## Backend

- Added Daraja client, callback parser, payment schemas/orchestration, provider status query, pending/confirmed payment repository workflows, callback event replay protection, finance controls, ledger reversal support, notification provider boundary, staff provisioning/status operations, and permission groups.
- Extended borrower/admin projections with payment provider status, staff, and security audit data.
- Added focused unit/integration tests for phone normalization, provider request construction, callback parsing, duplicate callback replay, and amount mismatch safety.

## Frontend

- Replaced the staff preview login with a Supabase passwordless staff sign-in flow and server-side authorization check.
- Added bearer authentication to admin reads, real sign-out, repayment STK request UI, and fee-payment status UI after application submission.
- Added explicit pending/provider-confirmed language and preserved loading, empty, and error states.

## Database and operations

- Read-only inspected the hosted Supabase schema and migration history; no production DDL was applied.
- Added one proposal-only SQL file for append-only ledger triggers and reconciliation indexing.
- Added configuration, deployment, security, migration-impact, phase-status, and integration documentation.

## Deliberately excluded

- `.env*`, service-role keys, Daraja credentials, raw callbacks, `node_modules`, virtual environments, `.git`, build caches, and unrelated legacy assets.
- No fabricated live-provider success, no automatic B2C disbursement claim, and no invented risk/KYC/reporting data.
