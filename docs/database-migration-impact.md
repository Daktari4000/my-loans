# Database migration impact

## Live inspection performed

Project `ufehwksvcqvuckegxstw` (`Hustler`, `eu-west-2`) was inspected read-only. Public tables are RLS-enabled. The hosted schema already contains `payment_status`, `provider`, `provider_request_id`, `provider_transaction_id`, `confirmed_at`, `callback_payload_sha256`, and `payment_provider_events`. It also already has unique indexes for `(provider, provider_request_id)`, `(provider, provider_transaction_id)`, and `(provider, provider_event_key)`. The existing `consume_id_last4_attempt` function is `SECURITY DEFINER` with `SET search_path TO ''`.

Hosted migrations observed include the security foundation, pricing baseline, lending core, application details/tracking, and Safaricom payment confirmation migration. No production migration was run by this task.

## Proposed change

`supabase/proposals/20261219000500_financial_integrity.sql` proposes:

1. Append-only triggers for `ledger_journals` and `ledger_entries`, rejecting update/delete and requiring compensating journals.
2. An index on `payment_records(payment_status, recorded_at DESC)` for reconciliation queues.

## Compatibility and rollback

- The proposal adds no columns and does not rewrite existing rows.
- The preflight comments must be executed and reviewed before approval.
- Trigger installation can expose existing maintenance scripts that mutate ledger rows; those callers must be migrated to compensating journals first.
- Rollback statements are included at the bottom of the proposal. Rollback is an emergency exception because it temporarily removes the append-only guard.
- Apply through the approved Supabase migration path only after staging validation, backup verification, and a restore rehearsal.
