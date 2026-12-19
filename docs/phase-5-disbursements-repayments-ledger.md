# Phase 5 — Disbursements, repayments, and ledger

## Disbursement control

Loan creation remains gated by `record_confirmed_disbursement`, which checks the offered principal, creates the schedule, transitions the application to `DISBURSED`, creates the active loan, records the disbursement, and posts a balanced ledger journal. The HTTP manual-confirmation route is finance-only and requires an idempotency key plus an external reconciliation reference.

The current live schema does not contain provider-attempt metadata on `disbursement_records`, and no B2C credentials or approved payout workflow were supplied. Therefore this phase does not pretend that a B2C payout succeeded. A finance officer must confirm a verified provider or bank reconciliation reference through the controlled endpoint. Adding a real B2C initiation workflow requires a reviewed schema for the provider request/result IDs and a maker-checker decision.

## Repayment control

Repayment STK requests create a pending `payment_records` row first. The callback must match the checkout ID and exact amount. Confirmation allocates interest before principal, rejects overpayment for reconciliation, writes the receipt and digest, posts a balanced journal, records a notification event, and closes an active loan only when the schedule is fully paid.

## Ledger control

Posted journals are never edited by application code. `reverse_journal` creates an equal-and-opposite compensating journal. `supabase/proposals/20261219000500_financial_integrity.sql` proposes database triggers to make that append-only invariant fail closed, plus a reconciliation index. It is proposal-only and has not been applied.

## Tests

The callback integration tests cover success, replay, and amount mismatch. Existing workflow tests cover disbursement, repayment allocation, overpayment rejection, and loan closure. A PostgreSQL concurrency test and sandbox callback smoke test remain deployment gates.
