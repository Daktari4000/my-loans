from types import SimpleNamespace

from app.security.audit import record_event


class Query:
    def __init__(self):
        self.payload = None

    def insert(self, payload):
        self.payload = payload
        return self

    def execute(self):
        return SimpleNamespace(data=None)


class Database:
    def __init__(self):
        self.query = Query()

    def table(self, _name):
        return self.query


def test_security_audit_redacts_credentials_and_identity_numbers():
    db = Database()
    record_event(
        db,
        "00000000-0000-4000-8000-000000000001",
        "test",
        "success",
        {
            "access_token": "secret-token",
            "national_id_number": "12345678",
            "nested": {"refresh_token": "nested-secret"},
            "safe_reference": "HL-ABC123",
        },
    )
    metadata = db.query.payload["metadata"]
    assert metadata["access_token"] == "[REDACTED]"
    assert metadata["national_id_number"] == "[REDACTED]"
    assert metadata["nested"]["refresh_token"] == "[REDACTED]"
    assert metadata["safe_reference"] == "HL-ABC123"
    assert "secret-token" not in repr(db.query.payload)
    assert "12345678" not in repr(db.query.payload)
