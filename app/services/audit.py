from app.models import AuditLog


def record_audit(
    db, *, user_id: int | None, action: str, entity: str,
    entity_id: int | None = None, changes: dict | None = None,
    ip_address: str | None = None, user_agent: str | None = None,
) -> None:
    db.add(AuditLog(
        user_id=user_id,
        action=action,
        entity=entity,
        entity_id=entity_id,
        changes=changes,
        ip_address=ip_address,
        user_agent=user_agent,
    ))
