def record_event(db, actor_id: str, event_type: str, outcome: str, metadata=None):
    db.table("security_audit_events").insert({
        "actor_user_id": actor_id,
        "event_type": event_type,
        "outcome": outcome,
        "metadata": metadata or {},
    }).execute()
