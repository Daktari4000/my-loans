-- PROPOSAL ONLY. Do not copy into supabase/migrations and do not apply
-- until the compatibility report is approved.
-- Does not change loan_pricing_versions.status. initial-2026 stays draft.
-- Does not collect or store M-Pesa PINs, OTPs, or borrower-entered transaction codes.
-- Does not modify existing rows except by adding nullable or defaulted columns.

BEGIN;

ALTER TABLE public.borrower_profiles
    ADD COLUMN auth_user_id uuid UNIQUE REFERENCES auth.users(id) ON DELETE RESTRICT,
    ADD COLUMN account_status text NOT NULL DEFAULT 'pending'
        CHECK (account_status IN ('pending', 'active', 'suspended', 'disabled')),
    ADD COLUMN national_id_last4_hmac text,
    ADD COLUMN email text;

COMMENT ON COLUMN public.borrower_profiles.auth_user_id IS
    'Supabase Auth subject for this borrower. Null until an approved registration links the account. A payment event must not fill this column by itself.';
COMMENT ON COLUMN public.borrower_profiles.national_id_last4_hmac IS
    'Keyed HMAC of the national ID last four digits. Supplementary check only, never a password.';
COMMENT ON COLUMN public.borrower_profiles.national_id_number IS
    'Existing lending identifier. Plaintext retention and encryption remain an open business decision.';

ALTER TABLE public.loan_applications
    ADD COLUMN public_reference text;

CREATE UNIQUE INDEX loan_applications_public_reference_key
    ON public.loan_applications (public_reference);

COMMENT ON COLUMN public.loan_applications.public_reference IS
    'Borrower-facing tracking reference. Separate from the UUID primary key and not chosen by the client.';

ALTER TABLE public.application_events
    ADD COLUMN actor_user_id uuid,
    ADD COLUMN actor_kind text CHECK (actor_kind IS NULL OR actor_kind IN ('borrower', 'staff', 'system'));

-- The security foundation migration enables RLS on borrower_profiles only when
-- that table already exists. Lending tables are created later, so lock them here.
DO $$
DECLARE
    relation_name text;
BEGIN
    FOREACH relation_name IN ARRAY ARRAY[
        'borrower_profiles',
        'loan_applications',
        'application_events',
        'application_quotes',
        'loan_offers',
        'loans',
        'repayment_instalments',
        'payment_records',
        'repayment_allocations',
        'disbursement_records',
        'ledger_journals',
        'ledger_entries',
        'request_records',
        'notifications',
        'support_tickets',
        'loan_pricing_versions',
        'pricing_rules'
    ]
    LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', relation_name);
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon, authenticated', relation_name);
    END LOOP;
END $$;

COMMENT ON TABLE public.borrower_profiles IS
    'Borrower records. Direct browser roles have no table grants. The API uses the service connection and must scope every query to the authenticated borrower or an authorized staff role.';

COMMIT;
