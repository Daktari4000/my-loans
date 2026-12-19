# Phase 5 — Disbursements, repayments, and ledger

## Disbursement control

Loan creation remains gated by `record_confirmed_disbursement`, which checks the offered principal, creates the schedule, transitions the application to `DISBURSED`, creates the active loan, records the disbursement, and posts a balanced ledger journal. The HTTP manual-confirmation route is finance-only and requires an idempotency key plus an external reconciliation reference. There is no automatic approval or automatic disbursement path.

The repository includes a Safaricom B2C request/callback path based on the supplied Postman collection. It is a manual finance/admin action only; no job or callback can initiate a payout. It creates a separate `disbursement_attempts` record before contacting Safaricom, stores the provider conversation identifiers after acknowledgment, and creates the loan only after a matching successful callback contains the exact approved amount and a unique provider transaction identifier. The callback is replay-protected through `disbursement_provider_events`.

The production migration is `supabase/migrations/20261219000600_safaricom_b2c_disbursement.sql`. It has been applied and verified on the linked Supabase project. The manual B2C admin action remains disabled by `DARAJA_B2C_ADMIN_ENABLED=false` until public HTTPS callbacks, the provider IP allowlist and the sandbox callback smoke matrix are complete.

## Repayment control

Repayment STK requests create a pending `payment_records` row first. The callback must match the checkout ID and exact amount. Confirmation allocates interest before principal, rejects overpayment for reconciliation, writes the receipt and digest, posts a balanced journal, records a notification event, and closes an active loan only when the schedule is fully paid.

## Ledger control

Posted journals are never edited by application code. `reverse_journal` creates an equal-and-opposite compensating journal. `supabase/migrations/20261219000500_financial_integrity.sql` installs database triggers that fail closed on update/delete and adds the reconciliation index. It has been applied and verified; the live ledger currently contains zero journal or entry rows.

## Tests

The callback integration tests cover STK success/replay/amount mismatch and B2C success/replay/amount mismatch. Existing workflow tests cover disbursement, repayment allocation, overpayment rejection, and loan closure. A PostgreSQL concurrency test and real sandbox callback smoke test remain deployment gates.
