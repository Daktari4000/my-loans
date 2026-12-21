"""Transactional lending workflows. Callers supply an open transaction.

These methods do not contact a payment provider or establish the identity of
the caller. Confirmed payment methods are for trusted internal reconciliation.
"""

from datetime import date
from decimal import Decimal
import hashlib
import hmac
import json
from uuid import UUID, uuid4

from app.applications.state import validate_transition
from app.applications.details import application_details
from app.applications.service import prepare_application
from app.applications.tracking import new_public_reference
from app.ledger.service import LedgerEntry, reversal_entries, validate_balanced
from app.loans.service import Instalment
from app.pricing.service import (
    AVAILABLE_ENGINE_PRODUCT_CODE,
    AVAILABLE_ENGINE_VERSION,
    quote_package,
)
from app.repayments.service import InstalmentBalance, allocate_interest_first, money


def identifier():
    return str(uuid4())


def minor(value):
    return int(money(value) * 100)


def major(value):
    return Decimal(value) / 100


class LendingStore:
    """A transaction-scoped store. Use the transaction factory in connection.py."""

    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql, values=()):
        cursor = self.connection.cursor()
        cursor.execute(sql, values)
        return cursor

    def one(self, sql, values=()):
        row = self.execute(sql, values).fetchone()
        if row is None:
            raise ValueError("Record not found")
        return row

    def once(self, key, operation, payload, result_id, action):
        if not isinstance(key, str) or not key.strip() or len(key) > 200:
            raise ValueError("A request key of at most 200 characters is required")
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        inserted = self.execute(
            "INSERT INTO public.request_records (request_key, operation, payload, result_id) "
            "VALUES (%s, %s, %s, %s) ON CONFLICT (request_key) DO NOTHING",
            (key, operation, encoded, result_id),
        ).rowcount
        if not inserted:
            old_operation, old_payload, old_result = self.one(
                "SELECT operation, payload, result_id FROM public.request_records WHERE request_key = %s", (key,)
            )
            if (old_operation, old_payload) != (operation, encoded):
                raise ValueError("Request key already used for a different operation")
            return str(old_result)
        action()
        return result_id

    def create_profile(self, account_reference, full_name, national_id_number, *, key):
        if not account_reference.strip() or not full_name.strip():
            raise ValueError("Account reference and name are required")
        if not national_id_number.isascii() or not national_id_number.isdigit() or not 6 <= len(national_id_number) <= 10:
            raise ValueError("National ID must contain 6 to 10 digits")
        profile_id = identifier()
        last4_hmac = self._national_id_last4_hmac(national_id_number)

        def action():
            self.execute(
                "INSERT INTO public.borrower_profiles "
                "(id, account_reference, display_name, account_status, national_id_last4_hmac) "
                "VALUES (%s, %s, %s, 'pending', %s)",
                (profile_id, account_reference, full_name, last4_hmac),
            )
        # Do not persist the national ID or name in the request record.
        result = self.once(key, "create_profile", [account_reference, last4_hmac], profile_id, action)
        stored_name, stored_hmac = self.one(
            "SELECT display_name, national_id_last4_hmac FROM public.borrower_profiles WHERE id = %s", (result,)
        )
        if (stored_name, stored_hmac) != (full_name, last4_hmac):
            raise ValueError("Request key already used for different profile details")
        return result

    def provision_borrower(self, *, auth_user_id, email, full_name, national_id_number, last4_hmac_key):
        """Create or return the one profile owned by a verified Auth subject.

        The insert is idempotent on the database's unique Auth-user constraint.
        It is deliberately performed in the same transaction as application
        creation so a failed application cannot leave an orphaned profile.
        """
        try:
            normalized_auth_user_id = str(UUID(str(auth_user_id)))
        except (TypeError, ValueError, AttributeError) as exc:
            raise ValueError("Invalid authentication subject") from exc
        if not isinstance(full_name, str) or not 1 <= len(full_name.strip()) <= 160:
            raise ValueError("A valid borrower name is required")
        if not isinstance(national_id_number, str):
            raise ValueError("A valid national ID is required")
        if not national_id_number.isascii() or not national_id_number.isdigit() or not 6 <= len(national_id_number) <= 10:
            raise ValueError("A valid national ID is required")
        if not isinstance(last4_hmac_key, str) or not last4_hmac_key:
            raise ValueError("Identity verification is not configured")
        expected_hmac = self._national_id_last4_hmac(national_id_number, secret=last4_hmac_key)
        normalized_email = email.strip()[:320] if isinstance(email, str) and email.strip() else None

        def existing_profile():
            return self.execute(
                "SELECT id, account_status, national_id_last4_hmac "
                "FROM public.borrower_profiles WHERE auth_user_id = %s",
                (normalized_auth_user_id,),
            ).fetchone()

        existing = existing_profile()
        if existing:
            if existing[2] and not hmac.compare_digest(str(existing[2]), expected_hmac):
                raise ValueError("Identity details do not match the existing borrower profile")
            return str(existing[0]), existing[1]

        for _ in range(5):
            profile_id = identifier()
            account_reference = new_public_reference()
            inserted = self.execute(
                "INSERT INTO public.borrower_profiles "
                "(id, account_reference, display_name, auth_user_id, account_status, "
                "national_id_last4_hmac, email) VALUES (%s, %s, %s, %s, 'pending', %s, %s) "
                "ON CONFLICT DO NOTHING",
                (
                    profile_id,
                    account_reference,
                    full_name.strip(),
                    normalized_auth_user_id,
                    expected_hmac,
                    normalized_email,
                ),
            ).rowcount
            if inserted:
                return profile_id, "pending"
            existing = existing_profile()
            if existing:
                if existing[2] and not hmac.compare_digest(str(existing[2]), expected_hmac):
                    raise ValueError("Identity details do not match the existing borrower profile")
                return str(existing[0]), existing[1]
        raise ValueError("Could not provision borrower profile")

    def _national_id_last4_hmac(self, national_id_number, *, secret=None):
        """Store a keyed last-four fingerprint when the server secret is configured.

        The full national ID is never stored. The fingerprint is the only value
        used by the supplementary identity check.
        """
        from app.config import get_settings
        from app.security.id_check import fingerprint_last4

        if secret is None:
            secret = get_settings().id_last4_hmac_key
        if not secret:
            return None
        return fingerprint_last4(national_id_number[-4:], secret)

    def transition(self, application_id, target, reference=None):
        current, = self.one(
            "SELECT status FROM public.loan_applications WHERE id = %s FOR UPDATE", (application_id,)
        )
        validate_transition(current, target, confirmation_reference=reference)
        self.execute("UPDATE public.loan_applications SET status = %s WHERE id = %s", (target, application_id))
        event_number, = self.one(
            "SELECT COALESCE(MAX(event_number), 0) + 1 FROM public.application_events WHERE application_id = %s",
            (application_id,),
        )
        self.execute(
            "INSERT INTO public.application_events "
            "(id, application_id, previous_status, next_status, event_number, actor_user_id, actor_kind) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (identifier(), application_id, current, target, event_number,
             getattr(self, "actor_user_id", None), getattr(self, "actor_kind", None)),
        )
        self.execute(
            "INSERT INTO public.notifications (id, application_id, event_type) VALUES (%s, %s, %s)",
            (identifier(), application_id, target),
        )

    def submit_application(
        self, borrower_id, amount, *, key, version=AVAILABLE_ENGINE_VERSION, details=None
    ):
        quote = quote_package(amount)
        details = application_details({} if details is None else details)
        application_id = identifier()
        public_reference = self._allocate_public_reference()

        def action():
            self.one("SELECT id FROM public.borrower_profiles WHERE id = %s", (borrower_id,))
            policy = self.one(
                "SELECT p.policy_code, p.min_principal_minor, p.max_principal_minor, "
                "p.withdrawal_fee_mode, p.withdrawal_fee_rate_ppm, p.monthly_rate_bps, "
                "p.term_months, p.fee_treatment "
                "FROM public.pricing_amount_policies p "
                "JOIN public.loan_pricing_versions v ON v.version_code = p.version_code "
                "WHERE p.version_code = %s AND p.product_code = %s AND v.status = 'approved'",
                (version, AVAILABLE_ENGINE_PRODUCT_CODE),
            )
            principal_minor = minor(quote.principal)
            policy_code, minimum, maximum, fee_mode, fee_rate_ppm, monthly_rate_bps, term_months, fee_treatment = policy
            if not minimum <= principal_minor <= maximum:
                raise ValueError("Loan amount is outside the approved pricing policy")
            if fee_mode != "ceiling_package_then_largest_rate":
                raise ValueError("Approved pricing uses an unsupported amount policy")
            if quote.months != term_months or int(quote.monthly_rate * 10_000) != monthly_rate_bps:
                raise ValueError("Approved pricing differs from the implemented calculation")
            if fee_treatment != "separate":
                raise ValueError("The approved pricing policy must use a separate withdrawal fee")

            exact_rule = self.execute(
                "SELECT withdrawal_fee_minor FROM public.pricing_rules "
                "WHERE version_code = %s AND principal_minor = %s AND term_months = %s",
                (version, principal_minor, quote.months),
            ).fetchone()
            if exact_rule:
                expected_fee_minor = exact_rule[0]
                expected_basis = "exact_package"
            else:
                next_rule = self.execute(
                    "SELECT withdrawal_fee_minor FROM public.pricing_rules "
                    "WHERE version_code = %s AND principal_minor > %s AND term_months = %s "
                    "ORDER BY principal_minor LIMIT 1",
                    (version, principal_minor, quote.months),
                ).fetchone()
                if next_rule:
                    expected_fee_minor = next_rule[0]
                    expected_basis = "next_package_tier"
                else:
                    expected_fee_minor = (principal_minor * fee_rate_ppm + 500_000) // 1_000_000
                    expected_basis = "largest_package_rate"
            if expected_fee_minor != minor(quote.withdrawal_fee) or expected_basis != quote.pricing_basis:
                raise ValueError("Approved pricing differs from the implemented calculation")
            self.execute(
                "INSERT INTO public.loan_applications (id, borrower_id, application_details, public_reference) "
                "VALUES (%s, %s, %s::jsonb, %s)",
                (application_id, borrower_id, json.dumps(details), public_reference),
            )
            self.execute(
                "INSERT INTO public.application_quotes (id, application_id, version_code, principal_minor, "
                "term_months, interest_minor, fee_minor, total_repayment_minor, pricing_policy_code, pricing_basis) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (identifier(), application_id, version, minor(quote.principal), quote.months,
                 minor(quote.interest), minor(quote.withdrawal_fee), minor(quote.total_repayment),
                 policy_code, quote.pricing_basis),
            )
            self.transition(application_id, "SUBMITTED")
            self.execute("UPDATE public.loan_applications SET submitted_at = now() WHERE id = %s", (application_id,))
        result = self.once(key, "submit_application", [str(borrower_id), amount, version], application_id, action)
        stored, = self.one("SELECT application_details FROM public.loan_applications WHERE id = %s", (result,))
        if isinstance(stored, str):
            stored = json.loads(stored)
        if stored != details:
            raise ValueError("Request key already used for different application details")
        return result

    def _allocate_public_reference(self):
        for _ in range(5):
            candidate = new_public_reference()
            existing = self.execute(
                "SELECT 1 FROM public.loan_applications WHERE public_reference = %s", (candidate,)
            ).fetchone()
            if existing is None:
                return candidate
        raise ValueError("Could not allocate a tracking reference")

    def start_review(self, application_id, *, key):
        return self.once(key, "start_review", [str(application_id)], str(application_id),
                         lambda: self.transition(application_id, "UNDER_REVIEW"))

    def issue_offer(self, application_id, *, key):
        offer_id = identifier()
        def action():
            self.transition(application_id, "OFFER_READY")
            quote_id, = self.one("SELECT id FROM public.application_quotes WHERE application_id = %s", (application_id,))
            self.execute("INSERT INTO public.loan_offers (id, quote_id) VALUES (%s, %s)", (offer_id, quote_id))
        return self.once(key, "issue_offer", [str(application_id)], offer_id, action)

    def accept_offer(self, offer_id, *, key):
        def action():
            application_id, = self.one(
                "SELECT q.application_id FROM public.loan_offers o JOIN public.application_quotes q ON q.id = o.quote_id "
                "WHERE o.id = %s", (offer_id,),
            )
            self.transition(application_id, "OFFER_ACCEPTED")
            self.transition(application_id, "FEE_PAYMENT_PENDING")
            self.execute("UPDATE public.loan_offers SET accepted_at = now() WHERE id = %s", (offer_id,))
        return self.once(key, "accept_offer", [str(offer_id)], str(offer_id), action)

    def journal(self, reference, entries):
        validate_balanced(entries)
        journal_id = identifier()
        self.execute("INSERT INTO public.ledger_journals (id, reference) VALUES (%s,%s)", (journal_id, reference))
        for entry in entries:
            self.execute(
                "INSERT INTO public.ledger_entries (id, journal_id, account_code, debit_minor, credit_minor) "
                "VALUES (%s,%s,%s,%s,%s)",
                (identifier(), journal_id, entry.account, minor(entry.debit), minor(entry.credit)),
            )

    def reverse_journal(self, reference, *, key):
        """Post a compensating journal; the original ledger rows remain immutable."""
        if not reference.strip():
            raise ValueError('Journal reference is required')
        reversal_reference = 'reversal:' + reference
        entries = self.execute(
            "SELECT e.account_code, e.debit_minor, e.credit_minor FROM public.ledger_entries e "
            "JOIN public.ledger_journals j ON j.id = e.journal_id WHERE j.reference = %s ORDER BY e.id",
            (reference,),
        ).fetchall()
        if not entries:
            raise ValueError('Journal not found')
        proposed = tuple(LedgerEntry(r[0], debit=major(r[2]), credit=major(r[1])) for r in entries)
        result_id = identifier()
        def action():
            self.journal(reversal_reference, reversal_entries(proposed))
        return self.once(key, 'reverse_journal', [reference], result_id, action)

    def record_provider_event(self, *, provider_event_key, payment_id, payload_hash,
                              processing_status):
        """Persist callback metadata only; raw provider payloads are not stored."""
        if processing_status not in {'processed', 'rejected'}:
            raise ValueError('Invalid provider event status')
        event_id = identifier()
        cursor = self.execute(
            "INSERT INTO public.payment_provider_events "
            "(id, provider, provider_event_key, payment_id, event_type, payload_sha256, "
            "signature_verified, processing_status, processed_at) "
            "VALUES (%s,'SAFARICOM_MPESA',%s,%s,'PAYMENT_CONFIRMED',%s,false,%s,now()) "
            "ON CONFLICT (provider, provider_event_key) DO NOTHING",
            (event_id, provider_event_key, payment_id, payload_hash, processing_status),
        )
        return bool(cursor.rowcount)

    def create_pending_payment(self, *, application_id, purpose, amount, external_reference,
                               key, loan_id=None, request_fingerprint=None):
        """Create the provider attempt before network I/O, so retries have a durable anchor."""
        if purpose not in {'WITHDRAWAL_FEE', 'REPAYMENT'}:
            raise ValueError('Unsupported payment purpose')
        amount = money(amount)
        if amount <= 0 or not external_reference.strip():
            raise ValueError('Positive amount and payment reference are required')
        payment_id = identifier()

        def action():
            status, = self.one("SELECT status FROM public.loan_applications WHERE id = %s", (application_id,))
            if purpose == 'WITHDRAWAL_FEE' and status != 'FEE_PAYMENT_PENDING':
                raise ValueError('Withdrawal fee is not payable for this application')
            if purpose == 'REPAYMENT' and not loan_id:
                raise ValueError('A repayment must identify a loan')
            self.execute(
                "INSERT INTO public.payment_records "
                "(id, loan_id, application_id, purpose, amount_minor, external_reference, payment_status, provider) "
                "VALUES (%s,%s,%s,%s,%s,%s,'pending','SAFARICOM_MPESA')",
                (payment_id, loan_id, application_id, purpose, minor(amount), external_reference),
            )
        result = self.once(
            key, 'create_pending_payment',
            [str(application_id), str(loan_id) if loan_id else None, purpose, minor(amount), external_reference,
             request_fingerprint],
            payment_id, action,
        )
        row = self.one(
            "SELECT id, loan_id, application_id, purpose, amount_minor, external_reference, payment_status, "
            "provider, provider_request_id, provider_transaction_id, confirmed_at, recorded_at "
            "FROM public.payment_records WHERE id = %s", (result,),
        )
        return self.payment_row(row)

    @staticmethod
    def payment_row(row):
        provider_request_id = row[8]
        if isinstance(provider_request_id, str) and provider_request_id.startswith('LOCAL:'):
            provider_request_id = None
        return dict(
            id=str(row[0]), loan_id=str(row[1]) if row[1] else None, application_id=str(row[2]),
            purpose=row[3], amount_minor=row[4], amount=float(major(row[4])),
            external_reference=row[5], payment_status=row[6], provider=row[7],
            provider_request_id=provider_request_id, provider_transaction_id=row[9],
            confirmed_at=str(row[10]) if row[10] else None, recorded_at=str(row[11]),
        )

    def attach_provider_request(self, payment_id, *, provider_request_id, key=None):
        if not provider_request_id or len(provider_request_id) > 160:
            raise ValueError('Provider request identifier is invalid')
        def action():
            status, existing = self.one(
                "SELECT payment_status, provider_request_id FROM public.payment_records WHERE id = %s FOR UPDATE",
                (payment_id,),
            )
            if status != 'pending':
                return
            if existing and not str(existing).startswith('LOCAL:') and existing != provider_request_id:
                raise ValueError('Payment already has a provider request')
            self.execute(
                "UPDATE public.payment_records SET provider = 'SAFARICOM_MPESA', provider_request_id = %s "
                "WHERE id = %s", (provider_request_id, payment_id),
            )
        if key:
            self.once(key, 'attach_provider_request', [str(payment_id), provider_request_id], str(payment_id), action)
        else:
            action()

    def claim_payment_initiation(self, payment_id):
        """Claim the one provider network call for a pending payment.

        The local sentinel closes the race between two server requests that
        share an idempotency key before either request receives Daraja's
        checkout ID. A timeout leaves the payment pending for investigation;
        it is never silently re-issued.
        """
        sentinel = 'LOCAL:' + str(payment_id)
        cursor = self.execute(
            "UPDATE public.payment_records SET provider_request_id = %s "
            "WHERE id = %s AND payment_status = 'pending' AND provider_request_id IS NULL",
            (sentinel, payment_id),
        )
        return bool(cursor.rowcount)

    def mark_provider_payment_failed(self, payment_id, payload_hash=None):
        self.execute(
            "UPDATE public.payment_records SET payment_status = 'failed', callback_payload_sha256 = COALESCE(%s, callback_payload_sha256) "
            "WHERE id = %s AND payment_status = 'pending'", (payload_hash, payment_id),
        )

    def mark_provider_payment_rejected(self, payment_id, payload_hash=None):
        self.execute(
            "UPDATE public.payment_records SET callback_payload_sha256 = COALESCE(%s, callback_payload_sha256) "
            "WHERE id = %s", (payload_hash, payment_id),
        )

    def confirm_provider_payment(self, payment_id, provider_transaction_id, amount_minor,
                                payload_hash):
        """Confirm a matched callback and perform the appropriate domain transition."""
        row = self.one(
            "SELECT loan_id, application_id, purpose, amount_minor, payment_status "
            "FROM public.payment_records WHERE id = %s FOR UPDATE", (payment_id,),
        )
        if row[4] == 'confirmed':
            return
        if row[4] != 'pending' or row[3] != amount_minor:
            raise ValueError('Payment is not eligible for confirmation')
        if not provider_transaction_id:
            raise ValueError('Provider receipt is required')
        self.execute(
            "UPDATE public.payment_records SET payment_status = 'confirmed', provider_transaction_id = %s, "
            "confirmed_at = now(), callback_payload_sha256 = %s WHERE id = %s",
            (provider_transaction_id, payload_hash, payment_id),
        )
        amount = major(amount_minor)
        if row[2] == 'WITHDRAWAL_FEE':
            fee, = self.one("SELECT fee_minor FROM public.application_quotes WHERE application_id = %s", (row[1],))
            if fee != amount_minor:
                raise ValueError('Confirmed fee does not match the quote')
            self.transition(row[1], 'FEE_CONFIRMED', provider_transaction_id)
            self.journal('fee:' + provider_transaction_id, (
                LedgerEntry('cash', debit=amount), LedgerEntry('withdrawal_fee_income', credit=amount),
            ))
            self.transition(row[1], 'PROCESSING')
            return
        if row[2] == 'REPAYMENT':
            self._allocate_repayment_payment(
                payment_id, row[0], row[1], amount, provider_transaction_id,
            )
            return
        raise ValueError('Unsupported payment purpose')

    def _allocate_repayment_payment(self, payment_id, loan_id, application_id, amount, reference):
        status, = self.one("SELECT status FROM public.loans WHERE id = %s FOR UPDATE", (loan_id,))
        if status != 'ACTIVE':
            raise ValueError('Loan is not active')
        rows = self.execute(
            "SELECT i.id, i.instalment_number, i.due_date, i.principal_minor, i.interest_minor, "
            "COALESCE((SELECT SUM(a.principal_minor) FROM public.repayment_allocations a WHERE a.instalment_id = i.id), 0), "
            "COALESCE((SELECT SUM(a.interest_minor) FROM public.repayment_allocations a WHERE a.instalment_id = i.id), 0) "
            "FROM public.repayment_instalments i WHERE i.loan_id = %s ORDER BY i.instalment_number", (loan_id,),
        ).fetchall()
        ids = {r[1]: r[0] for r in rows}
        balances = tuple(InstalmentBalance(
            Instalment(r[1], date.fromisoformat(str(r[2])), major(r[3]), major(r[4])),
            major(r[5]), major(r[6]),
        ) for r in rows)
        result = allocate_interest_first(amount, balances)
        if result.unallocated:
            raise ValueError('Payment exceeds outstanding balance; reconciliation required')
        principal = interest = Decimal('0.00')
        for allocation in result.allocations:
            principal += allocation.principal
            interest += allocation.interest
            self.execute(
                "INSERT INTO public.repayment_allocations (payment_id, instalment_id, principal_minor, interest_minor) "
                "VALUES (%s,%s,%s,%s)",
                (payment_id, ids[allocation.instalment_number], minor(allocation.principal), minor(allocation.interest)),
            )
        entries = [LedgerEntry('cash', debit=amount)]
        if principal:
            entries.append(LedgerEntry('principal_receivable', credit=principal))
        if interest:
            entries.append(LedgerEntry('interest_income', credit=interest))
        self.journal('repayment:' + reference, tuple(entries))
        if sum((b.instalment.amount_due - b.principal_paid - b.interest_paid for b in balances), Decimal('0')) == amount:
            self.execute("UPDATE public.loans SET status = 'CLOSED' WHERE id = %s", (loan_id,))
        self.execute(
            "INSERT INTO public.notifications (id, application_id, event_type) VALUES (%s,%s,'REPAYMENT_RECORDED')",
            (identifier(), application_id),
        )

    def payment(self, payment_id):
        row = self.one(
            "SELECT id, loan_id, application_id, purpose, amount_minor, external_reference, payment_status, "
            "provider, provider_request_id, provider_transaction_id, confirmed_at, recorded_at "
            "FROM public.payment_records WHERE id = %s", (payment_id,),
        )
        return self.payment_row(row)

    def record_confirmed_fee(self, application_id, amount, external_reference, *, key):
        """Record an independently confirmed fee. Never call from a client assertion."""
        amount = money(amount)
        if not external_reference.strip():
            raise ValueError("Confirmation reference is required")
        payment_id = identifier()
        def action():
            fee, = self.one("SELECT fee_minor FROM public.application_quotes WHERE application_id = %s", (application_id,))
            if minor(amount) != fee or fee <= 0:
                raise ValueError("Confirmed fee does not match the quote")
            self.transition(application_id, "FEE_CONFIRMED", external_reference)
            self.execute(
                "INSERT INTO public.payment_records (id, application_id, purpose, amount_minor, external_reference, payment_status) "
                "VALUES (%s,%s,'WITHDRAWAL_FEE',%s,%s,'confirmed')", (payment_id, application_id, fee, external_reference),
            )
            self.journal("fee:" + external_reference, (
                LedgerEntry("cash", debit=amount), LedgerEntry("withdrawal_fee_income", credit=amount),
            ))
            self.transition(application_id, "PROCESSING")
        return self.once(key, "record_confirmed_fee", [str(application_id), minor(amount), external_reference], payment_id, action)

    def mark_disbursement_pending(self, application_id, *, key):
        return self.once(key, "mark_disbursement_pending", [str(application_id)], str(application_id),
                         lambda: self.transition(application_id, "DISBURSEMENT_PENDING"))

    def create_disbursement_attempt(self, application_id, recipient_msisdn, first_due: date, *, key):
        """Create one provider payout attempt before any money is sent.

        The attempt is deliberately separate from ``disbursement_records``:
        that table requires a loan, while a loan must not exist until the
        provider has independently confirmed the payout.
        """
        recipient_msisdn = str(recipient_msisdn).strip()
        if not recipient_msisdn or not isinstance(first_due, date):
            raise ValueError("A recipient and due date are required")
        attempt_id = identifier()
        recipient_fingerprint = hashlib.sha256(recipient_msisdn.encode('utf-8')).hexdigest()

        def action():
            status, principal, details = self.one(
                "SELECT a.status, q.principal_minor, a.application_details "
                "FROM public.loan_applications a "
                "JOIN public.application_quotes q ON q.application_id = a.id "
                "WHERE a.id = %s", (application_id,),
            )
            if status != 'PROCESSING':
                raise ValueError("The application is not ready for disbursement")
            if isinstance(details, str):
                details = json.loads(details)
            stored_phone = details.get('mpesa_phone') if isinstance(details, dict) else None
            if not stored_phone:
                raise ValueError("The application has no recorded M-Pesa disbursement number")
            from app.daraja.client import normalize_msisdn
            try:
                if normalize_msisdn(stored_phone) != recipient_msisdn:
                    raise ValueError("Recipient number does not match the application")
            except ValueError as exc:
                if str(exc) == "Recipient number does not match the application":
                    raise
                raise ValueError("The application has an invalid M-Pesa disbursement number") from exc
            active = self.execute(
                "SELECT id FROM public.disbursement_attempts "
                "WHERE application_id = %s AND status IN ('pending','submitting','submitted') "
                "ORDER BY created_at DESC LIMIT 1", (application_id,),
            ).fetchone()
            if active:
                raise ValueError("A disbursement request is already in progress")
            self.transition(application_id, 'DISBURSEMENT_PENDING')
            self.execute(
                "INSERT INTO public.disbursement_attempts "
                "(id, application_id, recipient_msisdn, amount_minor, first_due, status, provider) "
                "VALUES (%s,%s,%s,%s,%s,'pending','SAFARICOM_MPESA_B2C')",
                (attempt_id, application_id, recipient_msisdn, principal, first_due.isoformat()),
            )

        self.once(
            key,
            "create_disbursement_attempt",
            [str(application_id), recipient_fingerprint, first_due.isoformat()],
            attempt_id,
            action,
        )
        return self.disbursement_attempt(attempt_id)

    def disbursement_attempt(self, attempt_id):
        row = self.one(
            "SELECT id, application_id, recipient_msisdn, amount_minor, first_due, status, provider, "
            "originator_conversation_id, conversation_id, provider_transaction_id, provider_result_code, "
            "provider_result_description, created_at, updated_at, confirmed_at "
            "FROM public.disbursement_attempts WHERE id = %s", (attempt_id,),
        )
        return {
            'id': str(row[0]), 'application_id': str(row[1]), 'recipient_msisdn': row[2],
            'amount_minor': int(row[3]), 'first_due': str(row[4]), 'status': row[5],
            'provider': row[6], 'originator_conversation_id': row[7],
            'conversation_id': row[8], 'provider_transaction_id': row[9],
            'provider_result_code': row[10], 'provider_result_description': row[11],
            'created_at': row[12], 'updated_at': row[13], 'confirmed_at': row[14],
        }

    def claim_disbursement_attempt(self, attempt_id):
        cursor = self.execute(
            "UPDATE public.disbursement_attempts SET status = 'submitting', updated_at = now() "
            "WHERE id = %s AND status = 'pending'", (attempt_id,),
        )
        return bool(cursor.rowcount)

    def attach_disbursement_provider_request(self, attempt_id, *, originator_conversation_id,
                                             conversation_id, response_code, response_description):
        self.execute(
            "UPDATE public.disbursement_attempts SET status = 'submitted', "
            "originator_conversation_id = %s, conversation_id = %s, provider_result_code = %s, "
            "provider_result_description = %s, updated_at = now() WHERE id = %s",
            (originator_conversation_id, conversation_id, response_code, response_description, attempt_id),
        )
        return self.disbursement_attempt(attempt_id)

    def fail_disbursement_attempt(self, attempt_id, *, result_code=None, result_description=None):
        row = self.one(
            "SELECT application_id, status FROM public.disbursement_attempts WHERE id = %s FOR UPDATE",
            (attempt_id,),
        )
        self.execute(
            "UPDATE public.disbursement_attempts SET status = 'failed', provider_result_code = %s, "
            "provider_result_description = %s, updated_at = now() WHERE id = %s",
            (result_code, result_description, attempt_id),
        )
        if row[1] == 'submitting' or row[1] == 'submitted':
            self.transition(row[0], 'PROCESSING', result_description or 'Provider disbursement failed')

    def find_disbursement_attempt_for_callback(self, originator_conversation_id, conversation_id):
        return self.execute(
            "SELECT id, application_id, amount_minor, first_due, status, provider_transaction_id "
            "FROM public.disbursement_attempts "
            "WHERE originator_conversation_id = %s AND conversation_id = %s "
            "ORDER BY created_at DESC LIMIT 1",
            (originator_conversation_id, conversation_id),
        ).fetchone()

    def find_disbursement_attempt_by_transaction(self, transaction_id):
        return self.execute(
            "SELECT id FROM public.disbursement_attempts "
            "WHERE provider = 'SAFARICOM_MPESA_B2C' AND provider_transaction_id = %s",
            (transaction_id,),
        ).fetchone()

    def record_disbursement_provider_event(self, *, provider_event_key, attempt_id, payload_hash,
                                           processing_status):
        if processing_status not in {'processed', 'rejected'}:
            raise ValueError('Invalid disbursement provider event status')
        cursor = self.execute(
            "INSERT INTO public.disbursement_provider_events "
            "(id, provider, provider_event_key, disbursement_attempt_id, event_type, payload_sha256, "
            "signature_verified, processing_status, processed_at) "
            "VALUES (%s,'SAFARICOM_MPESA_B2C',%s,%s,'DISBURSEMENT_RESULT',%s,false,%s,now()) "
            "ON CONFLICT (provider, provider_event_key) DO NOTHING",
            (identifier(), provider_event_key, attempt_id, payload_hash, processing_status),
        )
        return bool(cursor.rowcount)

    def complete_disbursement_attempt(self, attempt_id, *, transaction_id, result_code, result_description,
                                      payload_hash, loan_id):
        self.execute(
            "UPDATE public.disbursement_attempts SET status = 'confirmed', "
            "provider_transaction_id = %s, provider_result_code = %s, provider_result_description = %s, "
            "callback_payload_sha256 = %s, confirmed_at = now(), updated_at = now() WHERE id = %s",
            (transaction_id, result_code, result_description, payload_hash, attempt_id),
        )
        return {'attempt_id': str(attempt_id), 'loan_id': str(loan_id), 'provider_transaction_id': transaction_id}

    def record_confirmed_disbursement(self, application_id, amount, external_reference, first_due: date, *, key):
        """Create a loan after an independently confirmed disbursement."""
        amount = money(amount)
        if amount <= 0 or not external_reference.strip():
            raise ValueError("Positive amount and confirmation reference are required")
        loan_id = identifier()
        def action():
            offer_id, principal, months, interest, fee = self.one(
                "SELECT o.id, q.principal_minor, q.term_months, q.interest_minor, q.fee_minor "
                "FROM public.loan_offers o JOIN public.application_quotes q ON q.id = o.quote_id "
                "WHERE q.application_id = %s", (application_id,),
            )
            if minor(amount) != principal:
                raise ValueError("Confirmed disbursement does not match the offered principal")
            plan = prepare_application(int(major(principal)), first_due=first_due, months=months)
            if minor(plan.quote.interest) != interest or minor(plan.quote.withdrawal_fee) != fee:
                raise ValueError("Stored quote differs from the implemented schedule")
            self.transition(application_id, "DISBURSED", external_reference)
            self.execute("INSERT INTO public.loans (id, offer_id, status) VALUES (%s,%s,'ACTIVE')", (loan_id, offer_id))
            for row in plan.schedule:
                self.execute(
                    "INSERT INTO public.repayment_instalments (id, loan_id, instalment_number, due_date, principal_minor, interest_minor) "
                    "VALUES (%s,%s,%s,%s,%s,%s)",
                    (identifier(), loan_id, row.number, row.due_date.isoformat(), minor(row.principal_due), minor(row.interest_due)),
                )
            self.execute(
                "INSERT INTO public.disbursement_records (id, loan_id, amount_minor, external_reference) VALUES (%s,%s,%s,%s)",
                (identifier(), loan_id, principal, external_reference),
            )
            self.journal("disbursement:" + external_reference, (
                LedgerEntry("principal_receivable", debit=major(principal)), LedgerEntry("cash", credit=major(principal)),
            ))
        return self.once(key, "record_confirmed_disbursement", [str(application_id), minor(amount), external_reference, first_due.isoformat()], loan_id, action)

    def record_confirmed_repayment(self, loan_id, amount, external_reference, *, key):
        """Allocate a confirmed repayment. Excess requires a separate decision."""
        amount = money(amount)
        if amount <= 0 or not external_reference.strip():
            raise ValueError("Positive amount and confirmation reference are required")
        payment_id = identifier()
        def action():
            application_id, status = self.one(
                "SELECT q.application_id, l.status FROM public.loans l JOIN public.loan_offers o ON o.id = l.offer_id "
                "JOIN public.application_quotes q ON q.id = o.quote_id WHERE l.id = %s FOR UPDATE OF l", (loan_id,),
            )
            if status != "ACTIVE":
                raise ValueError("Loan is not active")
            rows = self.execute(
                "SELECT i.id, i.instalment_number, i.due_date, i.principal_minor, i.interest_minor, "
                "COALESCE((SELECT SUM(a.principal_minor) FROM public.repayment_allocations a WHERE a.instalment_id = i.id), 0), "
                "COALESCE((SELECT SUM(a.interest_minor) FROM public.repayment_allocations a WHERE a.instalment_id = i.id), 0) "
                "FROM public.repayment_instalments i WHERE i.loan_id = %s ORDER BY i.instalment_number", (loan_id,),
            ).fetchall()
            ids = {r[1]: r[0] for r in rows}
            balances = tuple(InstalmentBalance(
                Instalment(r[1], date.fromisoformat(str(r[2])), major(r[3]), major(r[4])),
                major(r[5]), major(r[6]),
            ) for r in rows)
            result = allocate_interest_first(amount, balances)
            if result.unallocated:
                raise ValueError("Payment exceeds outstanding balance; reconciliation required")
            self.execute(
                "INSERT INTO public.payment_records (id, loan_id, application_id, purpose, amount_minor, external_reference, payment_status) "
                "VALUES (%s,%s,%s,'REPAYMENT',%s,%s,'confirmed')", (payment_id, loan_id, application_id, minor(amount), external_reference),
            )
            principal = interest = Decimal("0.00")
            for allocation in result.allocations:
                principal += allocation.principal
                interest += allocation.interest
                self.execute(
                    "INSERT INTO public.repayment_allocations (payment_id, instalment_id, principal_minor, interest_minor) "
                    "VALUES (%s,%s,%s,%s)", (payment_id, ids[allocation.instalment_number], minor(allocation.principal), minor(allocation.interest)),
                )
            entries = [LedgerEntry("cash", debit=amount)]
            if principal:
                entries.append(LedgerEntry("principal_receivable", credit=principal))
            if interest:
                entries.append(LedgerEntry("interest_income", credit=interest))
            self.journal("repayment:" + external_reference, tuple(entries))
            if sum((b.instalment.amount_due - b.principal_paid - b.interest_paid for b in balances), Decimal("0")) == amount:
                self.execute("UPDATE public.loans SET status = 'CLOSED' WHERE id = %s", (loan_id,))
            self.execute("INSERT INTO public.notifications (id, application_id, event_type) VALUES (%s,%s,'REPAYMENT_RECORDED')",
                         (identifier(), application_id))
        return self.once(key, "record_confirmed_repayment", [str(loan_id), minor(amount), external_reference], payment_id, action)

    def create_support_ticket(self, borrower_id, subject, message, *, key):
        if not subject.strip() or len(subject) > 160 or not message.strip() or len(message) > 4000:
            raise ValueError("A subject and message within the allowed lengths are required")
        ticket_id = identifier()
        def action():
            self.one("SELECT id FROM public.borrower_profiles WHERE id = %s", (borrower_id,))
            self.execute(
                "INSERT INTO public.support_tickets (id, borrower_id, subject, message) VALUES (%s,%s,%s,%s)",
                (ticket_id, borrower_id, subject, message),
            )
        # Keep message contents out of the request record.
        result = self.once(key, "create_support_ticket", [str(borrower_id)], ticket_id, action)
        stored = self.one("SELECT subject, message FROM public.support_tickets WHERE id = %s", (result,))
        if tuple(stored) != (subject, message):
            raise ValueError("Request key already used for a different ticket")
        return result

    def record_review_decision(self, application_id, decision, *, key):
        """Record a review outcome other than an offer."""
        if decision not in {"MORE_INFORMATION_REQUIRED", "DECLINED", "UNDER_REVIEW", "CANCELLED"}:
            raise ValueError("Unsupported review decision")
        return self.once(key, "review_decision", [str(application_id), decision], str(application_id),
                         lambda: self.transition(application_id, decision))

    def update_support_status(self, ticket_id, status, *, key):
        if status not in {"IN_PROGRESS", "CLOSED"}:
            raise ValueError("Unsupported support status")
        def action():
            current, = self.one("SELECT status FROM public.support_tickets WHERE id = %s FOR UPDATE", (ticket_id,))
            allowed = {"OPEN": {"IN_PROGRESS", "CLOSED"}, "IN_PROGRESS": {"CLOSED"}, "CLOSED": set()}
            if status not in allowed[current]:
                raise ValueError("Invalid support status transition")
            self.execute("UPDATE public.support_tickets SET status = %s WHERE id = %s", (status, ticket_id))
        return self.once(key, "update_support_status", [str(ticket_id), status], str(ticket_id), action)
