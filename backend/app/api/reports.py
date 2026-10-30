from datetime import date

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.patients import clinician
from app.database import get_db
from app.models import AuditLog, MedicalRecord, Notification, Role, User
from app.schemas.schemas import AuditOut, NotificationOut
from app.security.auth import client_ip, get_current_user, require_roles
from app.services import reports
from app.services.audit import audit

router = APIRouter(tags=["dashboard & reports"])


@router.get("/dashboard")
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == Role.admin:
        activity = [
            {
                "id": a.id,
                "text": f"{a.action} ({a.resource_type or '-'} {a.resource_id or ''})".strip(),
                "at": a.created_at,
            }
            for a in db.query(AuditLog).order_by(AuditLog.id.desc()).limit(8)
        ]
    else:
        activity = [
            {"id": r.id, "text": f"{r.category.value}: {r.title}", "at": r.created_at}
            for r in db.query(MedicalRecord).order_by(MedicalRecord.id.desc()).limit(8)
        ]
    notifications = (
        db.query(Notification)
        .filter(Notification.user_id == user.id, Notification.is_read.is_(False))
        .order_by(Notification.id.desc())
        .limit(5)
        .all()
    )
    return {
        "metrics": reports.dashboard_metrics(db),
        "trend": reports.analytics(db)["records_trend"],
        "recent_activity": activity,
        "notifications": [NotificationOut.model_validate(n) for n in notifications],
    }


@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.id.desc())
        .limit(50)
        .all()
    )


@router.post("/notifications/{notification_id}/read", status_code=204)
def mark_read(
    notification_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.get(Notification, notification_id)
    if n and n.user_id == user.id:
        n.is_read = True
        db.commit()


@router.get("/reports/analytics")
def analytics(
    months: int = Query(default=6, ge=1, le=24),
    _: User = Depends(clinician),
    db: Session = Depends(get_db),
):
    return reports.analytics(db, months)


def _csv(body: str, name: str) -> Response:
    return Response(
        body,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


@router.get("/reports/export/patients")
def export_patients(
    request: Request,
    status: str | None = Query(default=None, pattern="^(active|inactive|discharged)$"),
    user: User = Depends(clinician),
    db: Session = Depends(get_db),
):
    audit(db, user, "report.export", "patients", None, ip=client_ip(request))
    db.commit()
    return _csv(reports.export_patients_csv(db, status), "patients.csv")


@router.get("/reports/export/records")
def export_records(
    request: Request,
    category: str | None = Query(default=None, pattern="^[a-z_]+$"),
    start: date | None = None,
    end: date | None = None,
    user: User = Depends(clinician),
    db: Session = Depends(get_db),
):
    audit(db, user, "report.export", "records", None, ip=client_ip(request))
    db.commit()
    return _csv(reports.export_records_csv(db, category, start, end), "records.csv")


@router.get("/audit-logs", response_model=list[AuditOut])
def audit_logs(
    action: str | None = Query(default=None, max_length=60),
    limit: int = Query(default=100, ge=1, le=500),
    _: User = Depends(require_roles(Role.admin)),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action == action)
    return q.order_by(AuditLog.id.desc()).limit(limit).all()
