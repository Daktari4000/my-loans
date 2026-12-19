from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.routes.security import me, record_borrower_policy_acceptance
from app.security import dependencies
from app.security import jwt as jwt_module


ISSUER = "https://ufehwksvcqvuckegxstw.supabase.co/auth/v1"
AUDIENCE = "authenticated"
USER_ID = "00000000-0000-4000-8000-000000000001"


class FakeSigningKey:
    def __init__(self, key):
        self.key = key


class FakeJwksClient:
    def __init__(self, key):
        self.key = key

    def get_signing_key_from_jwt(self, _token):
        return FakeSigningKey(self.key)


@pytest.fixture
def key_pair():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    public_pem = private.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem


def make_token(private_key, **overrides):
    now = datetime.now(timezone.utc)
    claims = {
        "sub": USER_ID,
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
        "email": "borrower@example.com",
    }
    claims.update(overrides)
    return jwt.encode(claims, private_key, algorithm="RS256", headers={"kid": "test"})


@pytest.fixture
def configured_verifier(monkeypatch, key_pair):
    private_key, public_key = key_pair
    settings = SimpleNamespace(
        supabase_jwt_issuer=ISSUER,
        resolved_supabase_jwt_issuer=ISSUER,
        supabase_jwt_audience=AUDIENCE,
    )
    monkeypatch.setattr(jwt_module, "get_settings", lambda: settings)
    monkeypatch.setattr(jwt_module, "jwks_client", lambda: FakeJwksClient(public_key))
    return private_key


def test_valid_supabase_jwt_is_verified(configured_verifier):
    claims = jwt_module.verify_access_token(make_token(configured_verifier))
    assert claims["sub"] == USER_ID
    assert claims["aud"] == AUDIENCE


@pytest.mark.parametrize(
    "overrides",
    [
        {"iss": "https://attacker.example/auth/v1"},
        {"aud": "wrong-audience"},
        {"exp": int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp())},
    ],
)
def test_invalid_issuer_audience_or_expiration_is_rejected(configured_verifier, overrides):
    with pytest.raises(HTTPException) as error:
        jwt_module.verify_access_token(make_token(configured_verifier, **overrides))
    assert error.value.status_code == 401
    assert error.value.detail == "Authentication required"


def test_missing_bearer_token_is_rejected():
    with pytest.raises(HTTPException) as error:
        dependencies.current_claims(None)
    assert error.value.status_code == 401

    with pytest.raises(HTTPException) as error:
        dependencies.current_claims(HTTPAuthorizationCredentials(scheme="Basic", credentials="not-a-bearer"))
    assert error.value.status_code == 401


class Query:
    def __init__(self, row):
        self.row = row

    def select(self, _columns):
        return self

    def eq(self, _column, _value):
        return self

    def maybe_single(self):
        return self

    def execute(self):
        return SimpleNamespace(data=self.row)


class Database:
    def __init__(self, row):
        self.row = row

    def table(self, _name):
        return Query(self.row)


@pytest.mark.parametrize("status", ["pending", "suspended", "disabled"])
def test_non_active_borrowers_cannot_access_protected_context(status):
    with pytest.raises(HTTPException) as error:
        dependencies.borrower_context(
            claims={"sub": USER_ID},
            db=Database({"id": "borrower-1", "auth_user_id": USER_ID, "account_status": status}),
        )
    assert error.value.status_code == 403


def test_active_borrower_context_resolves_only_the_auth_subject():
    context = dependencies.borrower_context(
        claims={"sub": USER_ID},
        db=Database({
            "id": "borrower-1",
            "auth_user_id": USER_ID,
            "account_status": "active",
            "national_id_last4_hmac": None,
        }),
    )
    assert context["profile"]["id"] == "borrower-1"
    assert context["claims"]["sub"] == USER_ID


class EmptyResponseDatabase:
    class EmptyQuery:
        def select(self, _columns):
            return self

        def eq(self, _column, _value):
            return self

        def maybe_single(self):
            return self

        def execute(self):
            return None

    def table(self, _name):
        return self.EmptyQuery()


def test_empty_supabase_maybe_single_result_is_treated_as_no_row():
    with pytest.raises(HTTPException) as error:
        dependencies.borrower_context(
            claims={"sub": USER_ID},
            db=EmptyResponseDatabase(),
        )

    assert error.value.status_code == 403


def test_security_me_returns_forbidden_for_auth_user_without_profile():
    with pytest.raises(HTTPException) as error:
        me(claims={"sub": USER_ID, "email": "borrower@example.com"}, db=EmptyResponseDatabase())

    assert error.value.status_code == 403


class InsertQuery:
    def __init__(self, events):
        self.events = events

    def insert(self, payload):
        self.events.append(payload)
        return self

    def execute(self):
        return SimpleNamespace(data=[])


class PolicyAuditDatabase:
    def __init__(self, staff=None):
        self.staff = staff
        self.events = []

    def table(self, name):
        if name == "staff_members":
            return Query(self.staff)
        if name == "security_audit_events":
            return InsertQuery(self.events)
        raise AssertionError(f"unexpected table: {name}")


def test_borrower_policy_acceptance_is_recorded_with_server_controlled_versions():
    db = PolicyAuditDatabase()

    result = record_borrower_policy_acceptance(claims={"sub": USER_ID}, db=db)

    assert result["data"]["accepted"] is True
    assert result["data"]["terms_version"] == "2026-03"
    assert db.events[0]["actor_user_id"] == USER_ID
    assert db.events[0]["event_type"] == "borrower_terms_privacy_acceptance"
    assert db.events[0]["outcome"] == "success"
    assert db.events[0]["metadata"]["terms_path"] == "/compliance/terms"
    assert db.events[0]["metadata"]["privacy_path"] == "/compliance/privacy"


def test_staff_cannot_create_a_borrower_policy_acceptance_record():
    with pytest.raises(HTTPException) as error:
        record_borrower_policy_acceptance(
            claims={"sub": USER_ID},
            db=PolicyAuditDatabase(staff={"id": "staff-1"}),
        )

    assert error.value.status_code == 403
