import logging

from sqlalchemy.orm import Session

from app.models import AuditLog, Notification, Role, User

logger = logging.getLogger("defiant.audit")


def audit(
    db: Session,
    user: User | None,
    action: str,
    resource_type: str | None = None,
    resource_id: object | None = None,
    detail: str | None = None,
    ip: str | None = None,
) -> None:
    """Record a sensitive operation. Never put PHI in `detail`."""
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else None,
            detail=detail,
            ip_address=ip,
        )
    )
    logger.info(
        "action=%s user=%s resource=%s:%s",
        action,
        user.id if user else None,
        resource_type,
        resource_id,
    )


def notify_clinicians(db: Session, message: str, level: str = "warning") -> None:
    recipients = (
        db.query(User)
        .filter(User.is_active.is_(True), User.role.in_([Role.admin, Role.provider]))
        .all()
    )
    for r in recipients:
        db.add(Notification(user_id=r.id, message=message, level=level))
