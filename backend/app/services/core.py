from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Patient, User
from app.schemas.schemas import PatientCreate, PatientUpdate
from app.security.passwords import hash_password, verify_password


def _utc(dt: datetime) -> datetime:
    # SQLite returns naive datetimes; treat them as UTC.
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def authenticate(db: Session, email: str, password: str) -> User:
    s = get_settings()
    user = db.scalar(select(User).where(func.lower(User.email) == email.lower()))
    invalid = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    if user is None:
        # Equalize timing so account existence isn't leaked.
        verify_password(password, "$2b$12$" + "." * 53)
        raise invalid
    now = datetime.now(timezone.utc)
    if user.locked_until and _utc(user.locked_until) > now:
        raise HTTPException(
            status.HTTP_423_LOCKED, "Account temporarily locked. Try again later."
        )
    if not verify_password(password, user.password_hash):
        user.failed_logins += 1
        if user.failed_logins >= s.max_failed_logins:
            user.locked_until = now + timedelta(minutes=s.lockout_minutes)
            user.failed_logins = 0
        db.commit()
        raise invalid
    if not user.is_active:
        raise invalid
    user.failed_logins = 0
    user.locked_until = None
    db.commit()
    return user


def create_user(db: Session, email: str, full_name: str, password: str, role) -> User:
    if db.scalar(select(User).where(func.lower(User.email) == email.lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    user = User(
        email=email.lower(),
        full_name=full_name,
        password_hash=hash_password(password),
        role=role,
    )
    db.add(user)
    db.flush()
    return user


def next_mrn(db: Session) -> str:
    last = db.scalar(select(func.max(Patient.id))) or 0
    return f"MRN{date.today().year}{last + 1:06d}"


def create_patient(db: Session, data: PatientCreate, user: User) -> Patient:
    patient = Patient(**data.model_dump(), mrn=next_mrn(db), created_by_id=user.id)
    db.add(patient)
    db.flush()
    return patient


def update_patient(db: Session, patient: Patient, data: PatientUpdate) -> Patient:
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(patient, k, v)
    return patient


def search_patients(
    db: Session,
    q: str | None,
    status_: str | None,
    gender: str | None,
    page: int,
    page_size: int,
):
    stmt = select(Patient)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Patient.first_name).like(like),
                func.lower(Patient.last_name).like(like),
                func.lower(Patient.mrn).like(like),
            )
        )
    if status_:
        stmt = stmt.where(Patient.status == status_)
    if gender:
        stmt = stmt.where(Patient.gender == gender)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(
        stmt.order_by(Patient.last_name, Patient.first_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return items, total
