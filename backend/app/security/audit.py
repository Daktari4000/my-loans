SENSITIVE_METADATA_KEYS = frozenset({
    "password", "pin", "otp", "token", "access_token", "refresh_token", "id_token",
    "authorization", "national_id", "national_id_number", "mpesa_pin",
})


def _safe_value(key, value):
    normalized_key = str(key).strip().lower()
    if normalized_key in SENSITIVE_METADATA_KEYS:
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(child_key): _safe_value(child_key, child_value) for child_key, child_value in value.items()}
    if isinstance(value, list):
        return [_safe_value("", child) for child in value]
    return value


def _safe_metadata(metadata):
    if not isinstance(metadata, dict):
        return {}
    return {str(key): _safe_value(key, value) for key, value in metadata.items()}


def record_event(db, actor_id: str, event_type: str, outcome: str, metadata=None):
    db.table("security_audit_events").insert({
        "actor_user_id": actor_id,
        "event_type": event_type,
        "outcome": outcome,
        "metadata": _safe_metadata(metadata),
    }).execute()
