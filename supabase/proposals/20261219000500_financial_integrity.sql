-- PROPOSAL ONLY. Do not apply without explicit production approval.
-- Purpose: make the append-only ledger invariant enforceable at the database boundary.
-- Preflight before approval:
--   SELECT COUNT(*) FROM public.ledger_journals;
--   SELECT COUNT(*) FROM public.ledger_entries;
--   SELECT reference, COUNT(*) FROM public.ledger_journals GROUP BY reference HAVING COUNT(*) > 1;
-- The hosted schema already has unique provider-request, provider-transaction,
-- and (provider, provider_event_key) indexes. This proposal does not recreate them.

BEGIN;

CREATE OR REPLACE FUNCTION public.reject_ledger_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
    RAISE EXCEPTION 'Ledger rows are append-only; post a compensating journal instead';
END;
$$;

CREATE TRIGGER ledger_journals_append_only
BEFORE UPDATE OR DELETE ON public.ledger_journals
FOR EACH ROW EXECUTE FUNCTION public.reject_ledger_mutation();

CREATE TRIGGER ledger_entries_append_only
BEFORE UPDATE OR DELETE ON public.ledger_entries
FOR EACH ROW EXECUTE FUNCTION public.reject_ledger_mutation();

CREATE INDEX ledger_payment_reconciliation_idx
ON public.payment_records (payment_status, recorded_at DESC);

COMMIT;

-- Rollback (only after confirming no concurrent journal writes):
-- DROP INDEX IF EXISTS public.ledger_payment_reconciliation_idx;
-- DROP TRIGGER IF EXISTS ledger_entries_append_only ON public.ledger_entries;
-- DROP TRIGGER IF EXISTS ledger_journals_append_only ON public.ledger_journals;
-- DROP FUNCTION IF EXISTS public.reject_ledger_mutation();
