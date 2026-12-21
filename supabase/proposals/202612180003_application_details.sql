-- DRAFT ONLY. Apply after the lending core proposal, following review.
-- Stores the business details supplied with an application.
BEGIN;
ALTER TABLE public.loan_applications
    ADD COLUMN application_details jsonb NOT NULL DEFAULT '{}'::jsonb;
COMMIT;
