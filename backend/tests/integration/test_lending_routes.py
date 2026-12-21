"""HTTP business workflow tests using an isolated synthetic database."""

import asyncio
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from app.database.repositories import LendingStore
from app.lending_portal import LendingPortal
from app.lending_routes import ApplicationContext, BorrowerContext
from app.main import create_app
from test_lending_workflow import TestConnection


class Response:
    def __init__(self, messages):
        start = next(message for message in messages if message["type"] == "http.response.start")
        self.status_code = start["status"]
        self.body = b"".join(message.get("body", b"") for message in messages
                             if message["type"] == "http.response.body")
        self.text = self.body.decode()

    def json(self):
        return json.loads(self.body)


class HttpClient:
    """Minimal in-process HTTP requests to the application."""
    def __init__(self, app):
        self.app = app

    def request(self, method, path, body=None, key=None):
        async def send_request():
            headers = [(b"content-type", b"application/json")]
            if key is not None:
                headers.append((b"idempotency-key", key.encode()))
            scope = {
                "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
                "method": method, "scheme": "http", "path": path, "raw_path": path.encode(),
                "query_string": b"", "headers": headers, "client": ("test", 1234),
                "server": ("test", 80),
            }
            messages = []
            delivered = False

            async def receive():
                nonlocal delivered
                if not delivered:
                    delivered = True
                    return {"type": "http.request", "body": json.dumps(body).encode() if body is not None else b"",
                            "more_body": False}
                await asyncio.Event().wait()

            async def send(message):
                messages.append(message)

            await self.app(scope, receive, send)
            return Response(messages)

        return asyncio.run(send_request())

    def get(self, path):
        return self.request("GET", path)

    def post(self, path, *, json, headers):
        return self.request("POST", path, json, headers["Idempotency-Key"])


class LendingRouteTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.create_function("now", 0, lambda: datetime.now(timezone.utc).isoformat())
        self.db.executescript(Path(__file__).with_name("lending_fixture.sql").read_text(encoding="utf-8"))
        self.db.execute("UPDATE loan_pricing_versions SET status = 'approved' WHERE version_code = 'available-engine-2026'")
        self.db.commit()
        with self.db:
            store = LendingStore(TestConnection(self.db))
            borrower = store.create_profile("HTTP-TEST", "Example", "12345678", key="profile-http")

        @contextmanager
        def transaction():
            with self.db:
                yield LendingStore(TestConnection(self.db))

        def borrower_context():
            return BorrowerContext(borrower, lambda store, offer_id, key: LendingPortal(store).accept_offer(offer_id, key=key))

        def staff_context():
            return None

        self.client = HttpClient(create_app(
            borrower_context=borrower_context, staff_context=staff_context,
            transaction_factory=transaction,
        ))

    def tearDown(self):
        self.db.close()

    def post(self, path, body, key):
        return self.client.post("/api/v1" + path, json=body, headers={"Idempotency-Key": key})

    def test_application_review_offer_and_dashboard(self):
        response = self.post("/applications", {"amount": 10000, "details": {"county": "Nairobi"}}, "submit-http")
        self.assertEqual(response.status_code, 200, response.text)
        application = response.json()["data"]["id"]
        repeat = self.post("/applications", {"amount": 10000, "details": {"county": "Nairobi"}}, "submit-http")
        self.assertEqual(repeat.json()["data"]["id"], application)
        response = self.post(f"/admin/applications/{application}/review", {"decision": "UNDER_REVIEW"}, "review-http")
        self.assertEqual(response.status_code, 200, response.text)
        response = self.post(f"/admin/applications/{application}/offer", {}, "offer-http")
        self.assertEqual(response.status_code, 200, response.text)
        offer = response.json()["data"]["id"]
        response = self.post(f"/offers/{offer}/accept", {}, "accept-http")
        self.assertEqual(response.status_code, 200, response.text)
        borrower = self.client.get("/api/v1/applications").json()["data"]
        admin = self.client.get("/api/v1/admin/applications").json()["data"]
        self.assertEqual(borrower[0]["status"], "FEE_PAYMENT_PENDING")
        self.assertEqual(admin[0]["id"], application)
        self.assertEqual(admin[0]["details"]["county"], "Nairobi")
        events = self.client.get(f"/api/v1/applications/{application}/events").json()["data"]
        self.assertEqual(events[-1]["new_status"], "FEE_PAYMENT_PENDING")

    def test_support_and_business_error(self):
        response = self.post("/support/tickets", {"subject": "Question", "message": "Please help"}, "ticket-http")
        self.assertEqual(response.status_code, 200, response.text)
        ticket = response.json()["data"]["id"]
        response = self.post(f"/admin/support/tickets/{ticket}/status", {"status": "CLOSED"}, "close-http")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.client.get("/api/v1/support/tickets").json()["data"][0]["status"], "CLOSED")
        response = self.post("/applications", {"amount": 17}, "invalid-http")
        self.assertEqual(response.status_code, 409)

    def test_borrower_cannot_read_another_borrowers_application_events(self):
        with self.db:
            other_borrower = LendingStore(TestConnection(self.db)).create_profile(
                "HTTP-OTHER", "Other Borrower", "87654321", key="profile-other"
            )
            other_application = LendingStore(TestConnection(self.db)).submit_application(
                other_borrower, 1000, key="submit-other"
            )
        response = self.client.get(f"/api/v1/applications/{other_application}/events")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"], [])

    def test_verified_auth_submission_provisions_pending_borrower(self):
        auth_user_id = "00000000-0000-4000-8000-000000000020"

        def application_context():
            return ApplicationContext(auth_user_id=auth_user_id, email="auth@example.com")

        app = create_app(
            borrower_context=lambda: BorrowerContext(
                "unused-borrower",
                lambda store, offer_id, key: LendingPortal(store).accept_offer(offer_id, key=key),
            ),
            staff_context=lambda: None,
            application_context=application_context,
            transaction_factory=lambda: self._transaction(),
        )
        client = HttpClient(app)
        body = {
            "amount": 10000,
            "full_name": "Auth Borrower",
            "national_id_number": "12345678",
            "details": {"county": "Nairobi"},
        }
        with patch("app.lending_portal.get_settings", return_value=type("Settings", (), {"id_last4_hmac_key": "test-secret"})()):
            first = client.post("/api/v1/applications", json=body, headers={"Idempotency-Key": "auth-submit"})
            repeat = client.post("/api/v1/applications", json=body, headers={"Idempotency-Key": "auth-submit"})
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(repeat.status_code, 200, repeat.text)
        self.assertEqual(first.json()["data"]["id"], repeat.json()["data"]["id"])
        self.assertEqual(first.json()["data"]["account_status"], "pending")
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM borrower_profiles WHERE auth_user_id = ?", (auth_user_id,)).fetchone()[0],
            1,
        )

        with self.db:
            self.db.execute("UPDATE borrower_profiles SET account_status = 'suspended' WHERE auth_user_id = ?", (auth_user_id,))
        with patch("app.lending_portal.get_settings", return_value=type("Settings", (), {"id_last4_hmac_key": "test-secret"})()):
            denied = client.post("/api/v1/applications", json=body, headers={"Idempotency-Key": "auth-submit-2"})
        self.assertEqual(denied.status_code, 403)

    @contextmanager
    def _transaction(self):
        with self.db:
            yield LendingStore(TestConnection(self.db))


if __name__ == "__main__":
    unittest.main()
