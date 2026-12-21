-- LOCAL MIGRATION CANDIDATE. Review before promotion to supabase/migrations.
-- Adds non-personal pricing reference data. Does not change existing records.
BEGIN;

CREATE TABLE public.loan_pricing_versions (
    version_code text PRIMARY KEY,
    status text NOT NULL CHECK (status IN ('draft', 'approved', 'retired')),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.pricing_rules (
    version_code text NOT NULL REFERENCES public.loan_pricing_versions(version_code),
    principal_minor bigint NOT NULL CHECK (principal_minor > 0),
    withdrawal_fee_minor bigint NOT NULL CHECK (withdrawal_fee_minor >= 0),
    monthly_rate_bps integer NOT NULL CHECK (monthly_rate_bps >= 0),
    term_months integer NOT NULL CHECK (term_months > 0),
    fee_treatment text CHECK (fee_treatment IN ('separate', 'deducted', 'financed')),
    PRIMARY KEY (version_code, principal_minor, term_months)
);

-- Fee treatment and product mapping await business approval.
INSERT INTO public.loan_pricing_versions (version_code, status)
VALUES ('initial-2026', 'draft');

INSERT INTO public.pricing_rules
    (version_code, principal_minor, withdrawal_fee_minor, monthly_rate_bps, term_months)
VALUES
    ('initial-2026', 100000, 19900, 160, 12),
    ('initial-2026', 300000, 29900, 160, 12),
    ('initial-2026', 500000, 39900, 160, 12),
    ('initial-2026', 1000000, 59900, 160, 12),
    ('initial-2026', 2000000, 99900, 160, 12),
    ('initial-2026', 3000000, 149900, 160, 12),
    ('initial-2026', 5000000, 160000, 160, 12),
    ('initial-2026', 10000000, 499900, 160, 12);

COMMIT;
