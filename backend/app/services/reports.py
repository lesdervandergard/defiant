import csv
import io
from collections import Counter
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import MedicalRecord, Patient, Priority, Role, User

_FORMULA_CHARS = ("=", "+", "-", "@", "\t", "\r")


def _safe(value) -> str:
    """Neutralize spreadsheet formula injection in exported cells."""
    s = "" if value is None else str(value)
    return "'" + s if s.startswith(_FORMULA_CHARS) else s


def _age(dob: date, today: date) -> int:
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def _month_keys(n: int, today: date) -> list[str]:
    keys, y, m = [], today.year, today.month
    for _ in range(n):
        keys.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(keys))


def dashboard_metrics(db: Session) -> dict:
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    return {
        "total_patients": db.scalar(select(func.count(Patient.id))) or 0,
        "active_patients": db.scalar(
            select(func.count(Patient.id)).where(Patient.status == "active")
        )
        or 0,
        "total_records": db.scalar(select(func.count(MedicalRecord.id))) or 0,
        "critical_records": db.scalar(
            select(func.count(MedicalRecord.id)).where(
                MedicalRecord.priority == Priority.critical
            )
        )
        or 0,
        "records_this_week": db.scalar(
            select(func.count(MedicalRecord.id)).where(
                MedicalRecord.created_at >= week_ago
            )
        )
        or 0,
        "active_providers": db.scalar(
            select(func.count(User.id)).where(
                User.role == Role.provider, User.is_active.is_(True)
            )
        )
        or 0,
    }


def analytics(db: Session, months: int = 6) -> dict:
    today = date.today()
    keys = _month_keys(months, today)
    first = date(int(keys[0][:4]), int(keys[0][5:]), 1)

    by_category = {
        c.value: n
        for c, n in db.execute(
            select(MedicalRecord.category, func.count()).group_by(MedicalRecord.category)
        )
    }
    by_priority = {
        p.value: n
        for p, n in db.execute(
            select(MedicalRecord.priority, func.count()).group_by(MedicalRecord.priority)
        )
    }
    by_gender = dict(
        db.execute(select(Patient.gender, func.count()).group_by(Patient.gender)).all()
    )
    by_status = dict(
        db.execute(select(Patient.status, func.count()).group_by(Patient.status)).all()
    )

    buckets = [("0-17", 0, 17), ("18-39", 18, 39), ("40-64", 40, 64), ("65+", 65, 200)]
    ages = Counter()
    for (dob,) in db.execute(select(Patient.date_of_birth)):
        a = _age(dob, today)
        for label, lo, hi in buckets:
            if lo <= a <= hi:
                ages[label] += 1
    by_age = [{"label": b[0], "count": ages[b[0]]} for b in buckets]

    monthly = Counter()
    for (created,) in db.execute(
        select(MedicalRecord.created_at).where(MedicalRecord.created_at >= first)
    ):
        monthly[created.strftime("%Y-%m")] += 1
    trend = [{"month": k, "count": monthly[k]} for k in keys]

    return {
        "records_by_category": by_category,
        "records_by_priority": by_priority,
        "patients_by_gender": by_gender,
        "patients_by_status": by_status,
        "patients_by_age": by_age,
        "records_trend": trend,
    }


def export_patients_csv(db: Session, status_: str | None) -> str:
    stmt = select(Patient).order_by(Patient.id)
    if status_:
        stmt = stmt.where(Patient.status == status_)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["mrn", "first_name", "last_name", "date_of_birth", "gender", "status"])
    for p in db.scalars(stmt):
        w.writerow(
            [_safe(x) for x in (p.mrn, p.first_name, p.last_name, p.date_of_birth, p.gender, p.status)]
        )
    return buf.getvalue()


def export_records_csv(
    db: Session,
    category: str | None,
    start: date | None,
    end: date | None,
) -> str:
    stmt = select(MedicalRecord, Patient.mrn).join(Patient).order_by(MedicalRecord.id)
    if category:
        stmt = stmt.where(MedicalRecord.category == category)
    if start:
        stmt = stmt.where(MedicalRecord.created_at >= datetime.combine(start, datetime.min.time()))
    if end:
        stmt = stmt.where(
            MedicalRecord.created_at < datetime.combine(end + timedelta(days=1), datetime.min.time())
        )
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "patient_mrn", "category", "priority", "title", "created_at"])
    for r, mrn in db.execute(stmt):
        w.writerow(
            [
                _safe(x)
                for x in (r.id, mrn, r.category.value, r.priority.value, r.title, r.created_at.isoformat())
            ]
        )
    return buf.getvalue()
