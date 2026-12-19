-- Enforce the product decision that only one active staff/admin account exists.
-- The account itself is provisioned separately as a controlled data operation.
BEGIN;

CREATE UNIQUE INDEX IF NOT EXISTS staff_members_single_active_idx
    ON public.staff_members ((true))
    WHERE status = 'active';

COMMENT ON INDEX public.staff_members_single_active_idx IS
    'At most one active staff/admin account is allowed by product policy.';

COMMIT;
