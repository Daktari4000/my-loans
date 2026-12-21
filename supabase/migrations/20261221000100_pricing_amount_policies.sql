-- Forward-only schema migration.
-- Adds configurable generalized pricing policies without changing existing
-- pricing_rules rows or borrower/application data.
BEGIN;

CREATE TABLE public.pricing_amount_policies (
    policy_code text PRIMARY KEY,
    version_code text NOT NULL REFERENCES public.loan_pricing_versions(version_code),
    product_code text NOT NULL,
    min_principal_minor bigint NOT NULL CHECK (min_principal_minor > 0),
    max_principal_minor bigint NOT NULL CHECK (max_principal_minor >= min_principal_minor),
    withdrawal_fee_mode text NOT NULL CHECK (
        withdrawal_fee_mode IN ('ceiling_package_then_largest_rate')
    ),
    withdrawal_fee_rate_ppm integer NOT NULL CHECK (withdrawal_fee_rate_ppm >= 0),
    monthly_rate_bps integer NOT NULL CHECK (monthly_rate_bps >= 0),
    term_months integer NOT NULL CHECK (term_months > 0),
    fee_treatment text NOT NULL CHECK (fee_treatment IN ('separate', 'deducted', 'financed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (version_code, product_code)
);

CREATE INDEX pricing_amount_policies_range_idx
    ON public.pricing_amount_policies (version_code, min_principal_minor, max_principal_minor);

COMMIT;
