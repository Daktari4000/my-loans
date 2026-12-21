-- TEST ONLY: SQLite representation of the proposed business tables.
-- DRAFT ONLY. Review before moving into supabase/migrations.
-- Adds non-personal pricing reference data. Does not change existing records.


CREATE TABLE loan_pricing_versions (
    version_code text PRIMARY KEY,
    status text NOT NULL CHECK (status IN ('draft', 'approved', 'retired')),
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE pricing_rules (
    version_code text NOT NULL REFERENCES loan_pricing_versions(version_code),
    principal_minor bigint NOT NULL CHECK (principal_minor > 0),
    withdrawal_fee_minor bigint NOT NULL CHECK (withdrawal_fee_minor >= 0),
    monthly_rate_bps integer NOT NULL CHECK (monthly_rate_bps >= 0),
    term_months integer NOT NULL CHECK (term_months > 0),
    fee_treatment text CHECK (fee_treatment IN ('separate', 'deducted', 'financed')),
    PRIMARY KEY (version_code, principal_minor, term_months)
);

CREATE TABLE pricing_amount_policies (
    policy_code text PRIMARY KEY,
    version_code text NOT NULL REFERENCES loan_pricing_versions(version_code),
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
    UNIQUE (version_code, product_code)
);

-- Fee treatment and product mapping await business approval.
INSERT INTO loan_pricing_versions (version_code, status)
VALUES ('initial-2026', 'draft');

INSERT INTO pricing_rules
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

INSERT INTO loan_pricing_versions (version_code, status)
VALUES ('available-engine-2026', 'draft');

INSERT INTO pricing_rules
    (version_code, principal_minor, withdrawal_fee_minor, monthly_rate_bps, term_months, fee_treatment)
VALUES
    ('available-engine-2026', 100000, 19900, 160, 12, 'separate'),
    ('available-engine-2026', 300000, 29900, 160, 12, 'separate'),
    ('available-engine-2026', 500000, 39900, 160, 12, 'separate'),
    ('available-engine-2026', 1000000, 59900, 160, 12, 'separate'),
    ('available-engine-2026', 2000000, 99900, 160, 12, 'separate'),
    ('available-engine-2026', 3000000, 149900, 160, 12, 'separate'),
    ('available-engine-2026', 5000000, 160000, 160, 12, 'separate'),
    ('available-engine-2026', 10000000, 499900, 160, 12, 'separate');

INSERT INTO pricing_amount_policies
    (policy_code, version_code, product_code, min_principal_minor,
     max_principal_minor, withdrawal_fee_mode, withdrawal_fee_rate_ppm,
     monthly_rate_bps, term_months, fee_treatment)
VALUES
    ('available-amount-engine-2026', 'available-engine-2026', 'ALL_SUPPORTED_PRODUCTS',
     100000, 200000000, 'ceiling_package_then_largest_rate', 49990,
     160, 12, 'separate');



-- DRAFT ONLY. Requires review and explicit approval before any execution.
-- Depends on 202612180001_pricing_baseline.sql.
-- Amounts are integer Kenyan shilling minor units (100 per KSh).
-- No existing rows are modified. No external payment is initiated.


CREATE TABLE borrower_profiles (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    account_reference text NOT NULL UNIQUE,
    display_name text NOT NULL,
    auth_user_id text UNIQUE,
    account_status text NOT NULL DEFAULT 'pending' CHECK (account_status IN ('pending','active','suspended','disabled')),
    national_id_last4_hmac text,
    email text,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE loan_applications (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    borrower_id uuid NOT NULL REFERENCES borrower_profiles(id),
    application_details text NOT NULL DEFAULT '{}',
    status text NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
        'DRAFT', 'SUBMITTED', 'UNDER_REVIEW', 'MORE_INFORMATION_REQUIRED',
        'OFFER_READY', 'OFFER_ACCEPTED', 'FEE_PAYMENT_PENDING', 'FEE_CONFIRMED',
        'PROCESSING', 'DISBURSEMENT_PENDING', 'DISBURSED', 'DECLINED', 'CANCELLED'
    )),
    public_reference text UNIQUE,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    submitted_at timestamptz
);
CREATE INDEX loan_applications_borrower_idx ON loan_applications(borrower_id, created_at);

CREATE TABLE application_events (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    application_id uuid NOT NULL REFERENCES loan_applications(id),
    previous_status text,
    next_status text NOT NULL,
    event_number integer NOT NULL CHECK (event_number > 0),
    actor_user_id text,
    actor_kind text CHECK (actor_kind IS NULL OR actor_kind IN ('borrower','staff','system')),
    recorded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (application_id, event_number)
);
CREATE INDEX application_events_application_idx ON application_events(application_id, recorded_at);

CREATE TABLE application_quotes (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    application_id uuid NOT NULL REFERENCES loan_applications(id),
    version_code text NOT NULL,
    principal_minor bigint NOT NULL CHECK (principal_minor > 0),
    term_months integer NOT NULL CHECK (term_months > 0),
    interest_minor bigint NOT NULL CHECK (interest_minor >= 0),
    fee_minor bigint NOT NULL CHECK (fee_minor >= 0),
    total_repayment_minor bigint NOT NULL CHECK (total_repayment_minor = principal_minor + interest_minor),
    pricing_policy_code text REFERENCES pricing_amount_policies(policy_code),
    pricing_basis text CHECK (pricing_basis IS NULL OR pricing_basis IN (
        'exact_package', 'next_package_tier', 'largest_package_rate'
    )),
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX application_quotes_application_idx ON application_quotes(application_id);

CREATE TABLE loan_offers (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    quote_id uuid NOT NULL UNIQUE REFERENCES application_quotes(id),
    offered_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    accepted_at timestamptz,
    expires_at timestamptz
);

CREATE TABLE loans (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    offer_id uuid NOT NULL UNIQUE REFERENCES loan_offers(id),
    status text NOT NULL CHECK (status IN ('PENDING', 'ACTIVE', 'CLOSED', 'CANCELLED')),
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE repayment_instalments (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    loan_id uuid NOT NULL REFERENCES loans(id),
    instalment_number integer NOT NULL CHECK (instalment_number > 0),
    due_date date NOT NULL,
    principal_minor bigint NOT NULL CHECK (principal_minor >= 0),
    interest_minor bigint NOT NULL CHECK (interest_minor >= 0),
    UNIQUE (loan_id, instalment_number)
);

CREATE TABLE payment_records (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    loan_id uuid REFERENCES loans(id),
    application_id uuid NOT NULL REFERENCES loan_applications(id),
    purpose text NOT NULL CHECK (purpose IN ('WITHDRAWAL_FEE', 'REPAYMENT')),
    amount_minor bigint NOT NULL CHECK (amount_minor > 0),
    external_reference text UNIQUE,
    recorded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    payment_status text NOT NULL DEFAULT 'pending' CHECK (payment_status IN ('pending', 'confirmed', 'failed', 'reversed')),
    provider text CHECK (provider IS NULL OR provider = 'SAFARICOM_MPESA'),
    provider_transaction_id text,
    provider_request_id text,
    confirmed_at timestamptz,
    callback_payload_sha256 text
);
CREATE INDEX payment_records_application_idx ON payment_records(application_id);
CREATE UNIQUE INDEX payment_records_provider_request_uidx ON payment_records(provider, provider_request_id) WHERE provider_request_id IS NOT NULL;
CREATE UNIQUE INDEX payment_records_provider_transaction_uidx ON payment_records(provider, provider_transaction_id) WHERE provider_transaction_id IS NOT NULL;

CREATE TABLE payment_provider_events (
    id uuid PRIMARY KEY,
    provider text NOT NULL CHECK (provider = 'SAFARICOM_MPESA'),
    provider_event_key text NOT NULL,
    payment_id uuid REFERENCES payment_records(id),
    event_type text NOT NULL CHECK (event_type = 'PAYMENT_CONFIRMED'),
    payload_sha256 text NOT NULL,
    signature_verified boolean NOT NULL,
    processing_status text NOT NULL CHECK (processing_status IN ('processed', 'rejected')),
    received_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    processed_at timestamptz,
    UNIQUE (provider, provider_event_key)
);

CREATE TABLE repayment_allocations (
    payment_id uuid NOT NULL REFERENCES payment_records(id),
    instalment_id uuid NOT NULL REFERENCES repayment_instalments(id),
    principal_minor bigint NOT NULL CHECK (principal_minor >= 0),
    interest_minor bigint NOT NULL CHECK (interest_minor >= 0),
    CHECK (principal_minor + interest_minor > 0),
    PRIMARY KEY (payment_id, instalment_id)
);

CREATE TABLE disbursement_records (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    loan_id uuid NOT NULL UNIQUE REFERENCES loans(id),
    amount_minor bigint NOT NULL CHECK (amount_minor > 0),
    external_reference text UNIQUE,
    recorded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE disbursement_attempts (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    application_id uuid NOT NULL REFERENCES loan_applications(id),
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
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    confirmed_at timestamptz
);
CREATE INDEX disbursement_attempts_application_idx ON disbursement_attempts(application_id, created_at DESC);
CREATE UNIQUE INDEX disbursement_attempts_originator_uidx
    ON disbursement_attempts(provider, originator_conversation_id)
    WHERE originator_conversation_id IS NOT NULL;
CREATE UNIQUE INDEX disbursement_attempts_conversation_uidx
    ON disbursement_attempts(provider, conversation_id)
    WHERE conversation_id IS NOT NULL;
CREATE UNIQUE INDEX disbursement_attempts_transaction_uidx
    ON disbursement_attempts(provider, provider_transaction_id)
    WHERE provider_transaction_id IS NOT NULL;

CREATE TABLE disbursement_provider_events (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    provider text NOT NULL CHECK (provider = 'SAFARICOM_MPESA_B2C'),
    provider_event_key text NOT NULL,
    disbursement_attempt_id uuid REFERENCES disbursement_attempts(id),
    event_type text NOT NULL CHECK (event_type = 'DISBURSEMENT_RESULT'),
    payload_sha256 text NOT NULL,
    signature_verified boolean NOT NULL DEFAULT 0,
    processing_status text NOT NULL CHECK (processing_status IN ('processed', 'rejected')),
    processed_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (provider, provider_event_key)
);

CREATE TABLE ledger_journals (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    reference text NOT NULL UNIQUE,
    recorded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE ledger_entries (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    journal_id uuid NOT NULL REFERENCES ledger_journals(id),
    account_code text NOT NULL,
    debit_minor bigint NOT NULL DEFAULT 0 CHECK (debit_minor >= 0),
    credit_minor bigint NOT NULL DEFAULT 0 CHECK (credit_minor >= 0),
    CHECK ((debit_minor > 0 AND credit_minor = 0) OR
           (credit_minor > 0 AND debit_minor = 0))
);
CREATE INDEX ledger_entries_journal_idx ON ledger_entries(journal_id);

CREATE TABLE request_records (
    request_key text PRIMARY KEY,
    operation text NOT NULL,
    payload text NOT NULL,
    result_id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE notifications (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    application_id uuid NOT NULL REFERENCES loan_applications(id),
    event_type text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX notifications_application_idx ON notifications(application_id, created_at);

CREATE TABLE support_tickets (
    id uuid PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    borrower_id uuid NOT NULL REFERENCES borrower_profiles(id),
    subject text NOT NULL,
    message text NOT NULL,
    status text NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'IN_PROGRESS', 'CLOSED')),
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX support_tickets_borrower_idx ON support_tickets(borrower_id, created_at);



-- Synthetic test pricing approval only.
UPDATE loan_pricing_versions SET status = 'approved';
UPDATE pricing_rules SET fee_treatment = 'separate';
