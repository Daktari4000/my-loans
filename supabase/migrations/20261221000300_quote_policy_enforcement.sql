-- Forward-only schema migration.
-- Allows application quotes to use the approved generalized amount policy.
-- Historical quotes may keep a NULL policy reference; new quotes created by
-- the application service must record both the policy and calculation basis.
BEGIN;

DO $$
DECLARE
    legacy_constraint text;
BEGIN
    -- PostgreSQL truncates generated constraint names at 63 bytes, so find
    -- the legacy key by its columns instead of depending on its name.
    SELECT c.conname
      INTO legacy_constraint
      FROM pg_constraint c
     WHERE c.conrelid = 'public.application_quotes'::regclass
       AND c.contype = 'f'
       AND pg_get_constraintdef(c.oid) LIKE
           'FOREIGN KEY (version_code, principal_minor, term_months)%';
    IF legacy_constraint IS NOT NULL THEN
        EXECUTE format(
            'ALTER TABLE public.application_quotes DROP CONSTRAINT %I',
            legacy_constraint
        );
    END IF;
END;
$$;

ALTER TABLE public.application_quotes
    ADD COLUMN pricing_policy_code text,
    ADD COLUMN pricing_basis text;

ALTER TABLE public.application_quotes
    ADD CONSTRAINT application_quotes_pricing_policy_code_fkey
        FOREIGN KEY (pricing_policy_code)
        REFERENCES public.pricing_amount_policies(policy_code),
    ADD CONSTRAINT application_quotes_pricing_basis_check
        CHECK (pricing_basis IS NULL OR pricing_basis IN (
            'exact_package', 'next_package_tier', 'largest_package_rate'
        ));

CREATE INDEX application_quotes_pricing_policy_idx
    ON public.application_quotes (pricing_policy_code);

CREATE OR REPLACE FUNCTION public.validate_application_quote_pricing()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    policy record;
    expected_fee_minor bigint;
    expected_interest_minor bigint;
    expected_basis text;
BEGIN
    -- Existing historical rows remain valid without a policy reference.
    IF NEW.pricing_policy_code IS NULL THEN
        RETURN NEW;
    END IF;

    SELECT p.policy_code,
           p.version_code,
           p.min_principal_minor,
           p.max_principal_minor,
           p.withdrawal_fee_mode,
           p.withdrawal_fee_rate_ppm,
           p.monthly_rate_bps,
           p.term_months,
           p.fee_treatment,
           v.status
      INTO policy
      FROM public.pricing_amount_policies p
      JOIN public.loan_pricing_versions v ON v.version_code = p.version_code
     WHERE p.policy_code = NEW.pricing_policy_code;

    IF NOT FOUND OR policy.status <> 'approved' THEN
        RAISE EXCEPTION 'Application quote pricing policy is not approved';
    END IF;
    IF NEW.version_code <> policy.version_code THEN
        RAISE EXCEPTION 'Application quote version does not match its pricing policy';
    END IF;
    IF NEW.principal_minor < policy.min_principal_minor
       OR NEW.principal_minor > policy.max_principal_minor THEN
        RAISE EXCEPTION 'Application quote principal is outside its pricing policy';
    END IF;
    IF NEW.term_months <> policy.term_months
       OR policy.withdrawal_fee_mode <> 'ceiling_package_then_largest_rate'
       OR policy.fee_treatment <> 'separate' THEN
        RAISE EXCEPTION 'Application quote terms do not match its pricing policy';
    END IF;

    SELECT r.withdrawal_fee_minor
      INTO expected_fee_minor
      FROM public.pricing_rules r
     WHERE r.version_code = NEW.version_code
       AND r.principal_minor = NEW.principal_minor
       AND r.term_months = NEW.term_months;
    IF expected_fee_minor IS NOT NULL THEN
        expected_basis := 'exact_package';
    ELSE
        SELECT r.withdrawal_fee_minor
          INTO expected_fee_minor
          FROM public.pricing_rules r
         WHERE r.version_code = NEW.version_code
           AND r.principal_minor > NEW.principal_minor
           AND r.term_months = NEW.term_months
         ORDER BY r.principal_minor
         LIMIT 1;
        IF expected_fee_minor IS NOT NULL THEN
            expected_basis := 'next_package_tier';
        ELSE
            expected_fee_minor := (
                NEW.principal_minor * policy.withdrawal_fee_rate_ppm + 500000
            ) / 1000000;
            expected_basis := 'largest_package_rate';
        END IF;
    END IF;

    expected_interest_minor := (
        NEW.principal_minor * policy.monthly_rate_bps * NEW.term_months + 5000
    ) / 10000;
    IF NEW.fee_minor <> expected_fee_minor
       OR NEW.interest_minor <> expected_interest_minor
       OR NEW.pricing_basis IS DISTINCT FROM expected_basis THEN
        RAISE EXCEPTION 'Application quote does not match its approved pricing policy';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER application_quotes_pricing_guard
    BEFORE INSERT OR UPDATE ON public.application_quotes
    FOR EACH ROW
    EXECUTE FUNCTION public.validate_application_quote_pricing();

COMMIT;
