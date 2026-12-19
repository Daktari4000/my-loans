-- Financial integrity boundary for the append-only lending ledger.
-- Forward-only production migration: reversals are compensating journals,
-- never updates or deletes of existing ledger rows.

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
