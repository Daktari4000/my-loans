-- LOCAL MIGRATION CANDIDATE. Depends on 20261219000200_lending_core.sql.
-- Stores the business details supplied with an application.
BEGIN;
ALTER TABLE public.loan_applications
    ADD COLUMN application_details jsonb NOT NULL DEFAULT '{}'::jsonb;
COMMIT;
