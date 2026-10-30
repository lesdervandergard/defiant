from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Patient, Role, User
from app.schemas.schemas import PatientCreate, PatientOut, PatientPage, PatientUpdate
from app.security.auth import client_ip, get_current_user, require_roles
from app.services import core
from app.services.audit import audit

router = APIRouter(prefix="/patients", tags=["patients"])
clinician = require_roles(Role.admin, Role.provider)


def get_patient_or_404(db: Session, patient_id: int) -> Patient:
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")
    return patient


@router.get("", response_model=PatientPage)
def list_patients(
    q: str | None = Query(default=None, max_length=100),
    status: str | None = Query(default=None, pattern="^(active|inactive|discharged)$"),
    gender: str | None = Query(default=None, pattern="^(female|male|other|unknown)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = core.search_patients(db, q, status, gender, page, page_size)
    return PatientPage(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=PatientOut, status_code=201)
def create_patient(
    body: PatientCreate,
    request: Request,
    user: User = Depends(clinician),
    db: Session = Depends(get_db),
):
    patient = core.create_patient(db, body, user)
    audit(db, user, "patient.create", "patient", patient.id, ip=client_ip(request))
    db.commit()
    return patient


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(
    patient_id: int,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = get_patient_or_404(db, patient_id)
    audit(db, user, "patient.view", "patient", patient.id, ip=client_ip(request))
    db.commit()
    return patient


@router.patch("/{patient_id}", response_model=PatientOut)
def update_patient(
    patient_id: int,
    body: PatientUpdate,
    request: Request,
    user: User = Depends(clinician),
    db: Session = Depends(get_db),
):
    patient = core.update_patient(db, get_patient_or_404(db, patient_id), body)
    audit(db, user, "patient.update", "patient", patient.id, ip=client_ip(request))
    db.commit()
    return patient


@router.delete("/{patient_id}", status_code=204)
def delete_patient(
    patient_id: int,
    request: Request,
    user: User = Depends(require_roles(Role.admin)),
    db: Session = Depends(get_db),
):
    patient = get_patient_or_404(db, patient_id)
    db.delete(patient)
    audit(db, user, "patient.delete", "patient", patient_id, ip=client_ip(request))
    db.commit()
