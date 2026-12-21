-- Forward-only data migration.
-- Activates the available-set quote engine for whole-KSh amounts from KSh
-- 1,000 through KSh 2,000,000. Existing exact package fees are copied into
-- the approved version unchanged.
BEGIN;

INSERT INTO public.loan_pricing_versions (version_code, status)
VALUES ('available-engine-2026', 'approved')
ON CONFLICT (version_code) DO NOTHING;

INSERT INTO public.pricing_rules
    (version_code, principal_minor, withdrawal_fee_minor, monthly_rate_bps, term_months, fee_treatment)
VALUES
    ('available-engine-2026', 100000, 19900, 160, 12, 'separate'),
    ('available-engine-2026', 300000, 29900, 160, 12, 'separate'),
    ('available-engine-2026', 500000, 39900, 160, 12, 'separate'),
    ('available-engine-2026', 1000000, 59900, 160, 12, 'separate'),
    ('available-engine-2026', 2000000, 99900, 160, 12, 'separate'),
    ('available-engine-2026', 3000000, 149900, 160, 12, 'separate'),
    ('available-engine-2026', 5000000, 160000, 160, 12, 'separate'),
    ('available-engine-2026', 10000000, 499900, 160, 12, 'separate')
ON CONFLICT (version_code, principal_minor, term_months) DO NOTHING;

-- 49,990 ppm = 4.999%, derived from the highest published package:
-- KSh 4,999 / KSh 100,000. Amounts are stored in minor units.
INSERT INTO public.pricing_amount_policies
    (policy_code, version_code, product_code, min_principal_minor,
     max_principal_minor, withdrawal_fee_mode, withdrawal_fee_rate_ppm,
     monthly_rate_bps, term_months, fee_treatment)
VALUES
    ('available-amount-engine-2026', 'available-engine-2026', 'ALL_SUPPORTED_PRODUCTS',
     100000, 200000000, 'ceiling_package_then_largest_rate', 49990,
     160, 12, 'separate')
ON CONFLICT (policy_code) DO NOTHING;

COMMIT;
