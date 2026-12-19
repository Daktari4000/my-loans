-- Safaricom B2C payout-attempt lifecycle.
-- A loan must not be created before the matching provider result is confirmed.
-- Forward-only production migration; failed attempts remain auditable.

BEGIN;

CREATE TABLE public.disbursement_attempts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id uuid NOT NULL REFERENCES public.loan_applications(id),
    recipient_msisdn text NOT NULL,
    amount_minor bigint NOT NULL CHECK (amount_minor > 0),
    first_due date NOT NULL,
    status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'submitting', 'submitted', 'confirmed', 'failed')),
    provider text NOT NULL DEFAULT 'SAFARICOM_MPESA_B2C'
        CHECK (provider = 'SAFARICOM_MPESA_B2C'),
    originator_conversation_id text,
    conversation_id text,
    provider_transaction_id text,
    provider_result_code text,
    provider_result_description text,
    callback_payload_sha256 text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    confirmed_at timestamptz
);

CREATE INDEX disbursement_attempts_application_idx
    ON public.disbursement_attempts(application_id, created_at DESC);
CREATE UNIQUE INDEX disbursement_attempts_originator_uidx
    ON public.disbursement_attempts(provider, originator_conversation_id)
    WHERE originator_conversation_id IS NOT NULL;
CREATE UNIQUE INDEX disbursement_attempts_conversation_uidx
    ON public.disbursement_attempts(provider, conversation_id)
    WHERE conversation_id IS NOT NULL;
CREATE UNIQUE INDEX disbursement_attempts_transaction_uidx
    ON public.disbursement_attempts(provider, provider_transaction_id)
    WHERE provider_transaction_id IS NOT NULL;

CREATE TABLE public.disbursement_provider_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    provider text NOT NULL CHECK (provider = 'SAFARICOM_MPESA_B2C'),
    provider_event_key text NOT NULL,
    disbursement_attempt_id uuid REFERENCES public.disbursement_attempts(id),
    event_type text NOT NULL CHECK (event_type = 'DISBURSEMENT_RESULT'),
    payload_sha256 text NOT NULL,
    signature_verified boolean NOT NULL DEFAULT false,
    processing_status text NOT NULL CHECK (processing_status IN ('processed', 'rejected')),
    processed_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (provider, provider_event_key)
);

ALTER TABLE public.disbursement_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.disbursement_provider_events ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.disbursement_attempts FROM anon, authenticated;
REVOKE ALL ON TABLE public.disbursement_provider_events FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON TABLE public.disbursement_attempts TO service_role;
GRANT SELECT, INSERT ON TABLE public.disbursement_provider_events TO service_role;

COMMENT ON TABLE public.disbursement_attempts IS
    'Provider payout attempts. A loan must not be created until the matching provider result is confirmed.';
COMMENT ON TABLE public.disbursement_provider_events IS
    'B2C callback replay and audit boundary. Raw provider payloads are not stored.';

COMMIT;
