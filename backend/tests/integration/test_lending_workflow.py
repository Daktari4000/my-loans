"""Exercise the business workflow in an isolated, synthetic database."""

from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
import sqlite3
import unittest

from app.database.repositories import LendingStore
from app.database.views import LendingViews
from app.lending_portal import LendingPortal
from app.security.id_check import fingerprint_last4


class TestCursor:
    def __init__(self, cursor):
        self.cursor = cursor

    def execute(self, sql, values):
        # SQLite has no row-level FOR UPDATE syntax. Concurrency requires
        # separate PostgreSQL integration tests before deployment.
        sql = sql.replace(" FOR UPDATE OF l", "").replace(" FOR UPDATE", "")
        self.cursor.execute(sql.replace("public.", "").replace("::jsonb", "").replace("%s", "?"), values)

    @property
    def rowcount(self):
        return self.cursor.rowcount

    def fetchone(self):
        return self.cursor.fetchone()

    def fetchall(self):
        return self.cursor.fetchall()


class TestConnection:
    def __init__(self, connection):
        self.connection = connection

    def cursor(self):
        return TestCursor(self.connection.cursor())


class LendingWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.create_function("now", 0, lambda: datetime.now(timezone.utc).isoformat())
        self.db.executescript(Path(__file__).with_name("lending_fixture.sql").read_text(encoding="utf-8"))
        # The committed pricing baseline stays draft. Lifecycle tests opt in locally.
        self.db.execute("UPDATE loan_pricing_versions SET status = 'approved' WHERE version_code = 'available-engine-2026'")
        self.db.commit()
        self.store = LendingStore(TestConnection(self.db))
        self.views = LendingViews(self.store)

    def tearDown(self):
        self.db.close()

    def test_portal_handoff_preserves_application_details(self):
        portal = LendingPortal(self.store)
        details = {"purpose": "Stock", "business_type": "Retail", "county": "Nairobi",
                   "description": "Restock the shop"}
        with self.db:
            borrower = self.store.create_profile("TEST-PORTAL", "Example", "12345678", key="profile-portal")
            application = portal.submit_application(borrower, 10000, details, key="submit-portal")
            self.assertEqual(application, portal.submit_application(borrower, 10000, details, key="submit-portal"))
        self.assertEqual(self.views.admin_view("applications")["data"][0]["details"], details)
        with self.db:
            portal.review_application(application["id"], "UNDER_REVIEW", key="review-portal")
            offer = portal.issue_offer(application["id"], key="offer-portal")
            portal.accept_offer(offer["id"], key="accept-portal")
            ticket = portal.create_support_ticket(borrower, "Question", "Please help", key="support-portal")
            portal.update_support_status(ticket["id"], "CLOSED", key="close-portal")
        self.assertEqual(self.views.borrower_view(borrower, "applications")[0]["status"], "FEE_PAYMENT_PENDING")
        self.assertEqual(self.views.borrower_view(borrower, "support")[0]["status"], "CLOSED")

    def test_application_details_are_part_of_the_request(self):
        with self.db:
            borrower = self.store.create_profile("TEST-DETAILS", "Example", "12345678", key="profile-details")
            self.store.submit_application(
                borrower,
                1000,
                key="details-key",
                details={"county": "Nairobi", "mpesa_phone": "0712345678"},
            )
        self.assertEqual(
            self.db.execute("SELECT application_details FROM loan_applications").fetchone()[0],
            '{"county": "Nairobi", "mpesa_phone": "0712345678"}',
        )
        with self.assertRaises(ValueError), self.db:
            self.store.submit_application(borrower, 1000, key="details-key", details={"county": "Kisumu"})
        with self.assertRaises(ValueError), self.db:
            self.store.submit_application(borrower, 1000, key="bad-details", details={"unknown": "value"})

    def test_generalized_engine_persists_an_arbitrary_large_amount(self):
        with self.db:
            borrower = self.store.create_profile("TEST-LARGE", "Large Amount Borrower", "12345678", key="profile-large")
            application_id = self.store.submit_application(borrower, 1_000_000, key="submit-large")
        quote = self.db.execute(
            "SELECT version_code, principal_minor, fee_minor, interest_minor, pricing_policy_code, pricing_basis "
            "FROM application_quotes WHERE application_id = ?",
            (application_id,),
        ).fetchone()
        self.assertEqual(quote, (
            "available-engine-2026", 100_000_000, 4_999_000, 19_200_000,
            "available-amount-engine-2026", "largest_package_rate",
        ))

    def test_full_lifecycle_and_dashboard_handoff(self):
        with self.db:
            borrower = self.store.create_profile("TEST-1", "Example Borrower", "12345678", key="profile-1")
            app = self.store.submit_application(borrower, 10000, key="submit-1")
        self.assertEqual(self.views.applications(borrower)[0]["status"], "SUBMITTED")
        self.assertEqual(self.views.admin_overview()["pending_applications"], 1)
        self.assertEqual(self.views.admin_view("approvals")["data"][0]["id"], app)
        with self.db:
            self.store.start_review(app, key="review-1")
            offer = self.store.issue_offer(app, key="offer-1")
            self.store.accept_offer(offer, key="accept-1")
        self.assertEqual(self.views.offers(borrower)[0]["offer_status"], "ACCEPTED")
        self.assertEqual(self.views.applications(borrower)[0]["status"], "FEE_PAYMENT_PENDING")
        with self.db:
            self.store.record_confirmed_fee(app, Decimal("599.00"), "TEST-FEE", key="fee-1")
            self.store.mark_disbursement_pending(app, key="pending-1")
            loan = self.store.record_confirmed_disbursement(app, Decimal("10000.00"), "TEST-DISBURSE", date(2028, 1, 31), key="disburse-1")
        self.assertEqual(len(self.views.schedule(borrower, loan)), 12)
        self.assertEqual(self.views.borrower_overview(borrower)["loans"][0]["status"], "ACTIVE")
        with self.db:
            payment = self.store.record_confirmed_repayment(loan, Decimal("1000.00"), "TEST-REPAY", key="repay-1")
            self.assertEqual(payment, self.store.record_confirmed_repayment(loan, Decimal("1000.00"), "TEST-REPAY", key="repay-1"))
        self.assertEqual(len(self.views.payments(borrower)), 2)
        self.assertEqual(self.views.admin_view("loans")["data"][0]["id"], loan)
        self.assertEqual(len(self.views.statement(borrower, loan)["instalments"]), 12)
        self.assertEqual([e["new_status"] for e in self.views.events(borrower, app)],
                         ["SUBMITTED", "UNDER_REVIEW", "OFFER_READY", "OFFER_ACCEPTED",
                          "FEE_PAYMENT_PENDING", "FEE_CONFIRMED", "PROCESSING", "DISBURSEMENT_PENDING", "DISBURSED"])
        for debit, credit in self.db.execute("SELECT SUM(debit_minor), SUM(credit_minor) FROM ledger_entries GROUP BY journal_id"):
            self.assertEqual(debit, credit)

    def test_repayment_closes_loan_and_overpayment_rolls_back(self):
        with self.db:
            borrower = self.store.create_profile("TEST-8", "Example", "12345678", key="profile-8")
            app = self.store.submit_application(borrower, 1000, key="submit-8")
            self.store.start_review(app, key="review-8")
            offer = self.store.issue_offer(app, key="offer-8")
            self.store.accept_offer(offer, key="accept-8")
            self.store.record_confirmed_fee(app, Decimal("199.00"), "FEE-8", key="fee-8")
            self.store.mark_disbursement_pending(app, key="pending-8")
        with self.assertRaises(ValueError), self.db:
            self.store.record_confirmed_disbursement(app, Decimal("900.00"), "DIS-8", date(2028, 1, 1), key="bad-dis-8")
        with self.db:
            loan = self.store.record_confirmed_disbursement(app, Decimal("1000.00"), "DIS-8", date(2028, 1, 1), key="dis-8")
        with self.assertRaises(ValueError), self.db:
            self.store.record_confirmed_repayment(loan, Decimal("1200.00"), "OVER-8", key="over-8")
        with self.db:
            self.store.record_confirmed_repayment(loan, Decimal("1192.00"), "REPAY-8", key="repay-8")
        self.assertEqual(self.views.loans(borrower)[0]["status"], "CLOSED")
        self.assertTrue(all(row["status"] == "PAID" for row in self.views.schedule(borrower, loan)))
        self.assertEqual(len(self.views.payments(borrower)), 2)

    def test_repeat_submission_and_conflicting_key(self):
        with self.db:
            borrower = self.store.create_profile("TEST-2", "Example", "12345678", key="profile-2")
            app = self.store.submit_application(borrower, 1000, key="submit-2")
            self.assertEqual(app, self.store.submit_application(borrower, 1000, key="submit-2"))
        with self.assertRaises(ValueError), self.db:
            self.store.submit_application(borrower, 3000, key="submit-2")
        self.assertEqual(len(self.views.applications(borrower)), 1)

    def test_failed_operation_rolls_back(self):
        with self.db:
            borrower = self.store.create_profile("TEST-3", "Example", "12345678", key="profile-3")
        with self.assertRaises(ValueError), self.db:
            self.store.submit_application(borrower, 1000, key="bad-version", version="missing")
        self.assertEqual(self.views.applications(borrower), [])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM request_records WHERE request_key = 'bad-version'").fetchone()[0], 0)

    def test_borrower_projections_are_scoped(self):
        with self.db:
            one = self.store.create_profile("TEST-4", "One", "12345678", key="profile-4")
            two = self.store.create_profile("TEST-5", "Two", "87654321", key="profile-5")
            app = self.store.submit_application(one, 1000, key="submit-4")
        self.assertEqual(self.views.applications(two), [])
        self.assertEqual(self.views.events(two, app), [])
        self.assertEqual(self.views.borrower_overview(two)["loans"], [])

    def test_auth_profile_provisioning_is_idempotent_and_hmac_only(self):
        identity = "00000000-0000-4000-8000-000000000010"
        with self.db:
            first, first_status = self.store.provision_borrower(
                auth_user_id=identity,
                email="borrower@example.com",
                full_name="Example Borrower",
                national_id_number="12345678",
                last4_hmac_key="test-secret",
            )
            second, second_status = self.store.provision_borrower(
                auth_user_id=identity,
                email="borrower@example.com",
                full_name="Example Borrower",
                national_id_number="12345678",
                last4_hmac_key="test-secret",
            )
        self.assertEqual(first, second)
        self.assertEqual((first_status, second_status), ("pending", "pending"))
        stored = self.store.one(
            "SELECT auth_user_id, account_status, national_id_last4_hmac "
            "FROM borrower_profiles WHERE id = %s", (first,)
        )
        self.assertEqual(stored[0], identity)
        self.assertEqual(stored[1], "pending")
        self.assertEqual(stored[2], fingerprint_last4("5678", "test-secret"))
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(borrower_profiles)").fetchall()}
        self.assertNotIn("national_id_number", columns)

    def test_auth_profile_provisioning_recovers_from_auth_unique_conflict(self):
        identity = "00000000-0000-4000-8000-000000000012"
        original = self.store

        class ConcurrentInsertStore(LendingStore):
            raced = False

            def execute(self, sql, values=()):
                if "INSERT INTO public.borrower_profiles" in sql and not self.raced:
                    self.raced = True
                    self.connection.cursor().execute(
                        "INSERT INTO public.borrower_profiles "
                        "(id, account_reference, display_name, auth_user_id, account_status, "
                        "national_id_last4_hmac, email) VALUES (%s, %s, %s, %s, 'pending', %s, %s)",
                        values,
                    )
                return super().execute(sql, values)

        self.store = ConcurrentInsertStore(self.store.connection)
        try:
            with self.db:
                profile, status = self.store.provision_borrower(
                    auth_user_id=identity,
                    email="borrower@example.com",
                    full_name="Example Borrower",
                    national_id_number="12345678",
                    last4_hmac_key="test-secret",
                )
            self.assertEqual(status, "pending")
            self.assertEqual(
                self.db.execute("SELECT COUNT(*) FROM borrower_profiles WHERE auth_user_id = ?", (identity,)).fetchone()[0],
                1,
            )
            self.assertEqual(
                self.db.execute("SELECT id FROM borrower_profiles WHERE auth_user_id = ?", (identity,)).fetchone()[0],
                profile,
            )
        finally:
            self.store = original

    def test_profile_and_application_roll_back_together_on_invalid_details(self):
        identity = "00000000-0000-4000-8000-000000000011"
        with self.assertRaises(ValueError), self.db:
            borrower, _ = self.store.provision_borrower(
                auth_user_id=identity,
                email="borrower@example.com",
                full_name="Example Borrower",
                national_id_number="12345678",
                last4_hmac_key="test-secret",
            )
            self.store.submit_application(
                borrower, 1000, details={"password": "not-a-credential"}, key="bad-auth-details"
            )
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM borrower_profiles WHERE auth_user_id = ?", (identity,)).fetchone()[0],
            0,
        )

    def test_unapproved_pricing_and_invalid_transition_are_rejected(self):
        with self.db:
            borrower = self.store.create_profile("TEST-6", "Example", "12345678", key="profile-6")
            app = self.store.submit_application(borrower, 1000, key="submit-6")
        with self.assertRaises(ValueError), self.db:
            self.store.accept_offer("missing", key="accept-missing")
        with self.assertRaises(ValueError), self.db:
            self.store.mark_disbursement_pending(app, key="invalid")
        with self.db:
            self.db.execute("UPDATE loan_pricing_versions SET status = 'draft'")
        with self.assertRaises(ValueError), self.db:
            self.store.submit_application(borrower, 1000, key="unapproved")

    def test_support_ticket_visible_in_borrower_view(self):
        with self.db:
            borrower = self.store.create_profile("TEST-7", "Example", "12345678", key="profile-7")
            ticket = self.store.create_support_ticket(borrower, "Question", "Test message", key="ticket-7")
        self.assertEqual(self.views.support(borrower)[0]["id"], ticket)
        with self.db:
            self.store.update_support_status(ticket, "CLOSED", key="close-ticket-7")
        self.assertEqual(self.views.admin_view("support")["data"][0]["status"], "CLOSED")


if __name__ == "__main__":
    unittest.main()
