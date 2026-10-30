import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.patients import clinician, get_patient_or_404
from app.config import get_settings
from app.database import get_db
from app.models import Attachment, MedicalRecord, Priority, RecordCategory, User
from app.schemas.schemas import AttachmentOut, RecordCreate, RecordOut, RecordUpdate
from app.security.auth import client_ip, get_current_user
from app.services.audit import audit, notify_clinicians

router = APIRouter(tags=["records"])

ALLOWED_UPLOADS = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".txt": "text/plain",
}
MAGIC = {".pdf": b"%PDF-", ".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}


def _get_record(db: Session, record_id: int) -> MedicalRecord:
    rec = db.get(MedicalRecord, record_id)
    if not rec:
        raise HTTPException(404, "Record not found")
    return rec


def _flag_critical(db: Session, rec: MedicalRecord) -> None:
    if rec.priority == Priority.critical:
        notify_clinicians(
            db, f"Critical record added: {rec.title[:120]} (patient #{rec.patient_id})"
        )


@router.get("/patients/{patient_id}/records", response_model=list[RecordOut])
def list_records(
    patient_id: int,
    request: Request,
    category: RecordCategory | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_patient_or_404(db, patient_id)
    stmt = select(MedicalRecord).where(MedicalRecord.patient_id == patient_id)
    if category:
        stmt = stmt.where(MedicalRecord.category == category)
    records = db.scalars(stmt.order_by(MedicalRecord.created_at.desc())).all()
    audit(db, user, "record.list", "patient", patient_id, ip=client_ip(request))
    db.commit()
    return records


@router.post("/patients/{patient_id}/records", response_model=RecordOut, status_code=201)
def create_record(
    patient_id: int,
    body: RecordCreate,
    request: Request,
    user: User = Depends(clinician),
    db: Session = Depends(get_db),
):
    get_patient_or_404(db, patient_id)
    rec = MedicalRecord(**body.model_dump(), patient_id=patient_id, author_id=user.id)
    db.add(rec)
    db.flush()
    _flag_critical(db, rec)
    audit(db, user, "record.create", "record", rec.id, ip=client_ip(request))
    db.commit()
    return rec


@router.get("/records/{record_id}", response_model=RecordOut)
def get_record(
    record_id: int,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = _get_record(db, record_id)
    audit(db, user, "record.view", "record", rec.id, ip=client_ip(request))
    db.commit()
    return rec


@router.patch("/records/{record_id}", response_model=RecordOut)
def update_record(
    record_id: int,
    body: RecordUpdate,
    request: Request,
    user: User = Depends(clinician),
    db: Session = Depends(get_db),
):
    rec = _get_record(db, record_id)
    was_critical = rec.priority == Priority.critical
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(rec, k, v)
    if not was_critical:
        _flag_critical(db, rec)
    audit(db, user, "record.update", "record", rec.id, ip=client_ip(request))
    db.commit()
    return rec


@router.delete("/records/{record_id}", status_code=204)
def delete_record(
    record_id: int,
    request: Request,
    user: User = Depends(clinician),
    db: Session = Depends(get_db),
):
    rec = _get_record(db, record_id)
    for att in rec.attachments:
        (Path(get_settings().upload_dir) / att.stored_name).unlink(missing_ok=True)
    db.delete(rec)
    audit(db, user, "record.delete", "record", record_id, ip=client_ip(request))
    db.commit()


@router.post(
    "/records/{record_id}/attachments", response_model=AttachmentOut, status_code=201
)
async def upload_attachment(
    record_id: int,
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(clinician),
    db: Session = Depends(get_db),
):
    s = get_settings()
    rec = _get_record(db, record_id)
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_UPLOADS:
        raise HTTPException(415, f"File type not allowed. Allowed: {', '.join(ALLOWED_UPLOADS)}")
    data = await file.read(s.max_upload_bytes + 1)
    if len(data) > s.max_upload_bytes:
        raise HTTPException(413, "File too large")
    if ext in MAGIC and not data.startswith(MAGIC[ext]):
        raise HTTPException(415, "File content does not match its extension")

    upload_dir = Path(s.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored = uuid.uuid4().hex + ext
    (upload_dir / stored).write_bytes(data)
    att = Attachment(
        record_id=rec.id,
        original_name=Path(file.filename).name[:255],
        stored_name=stored,
        content_type=ALLOWED_UPLOADS[ext],
        size_bytes=len(data),
        uploaded_by_id=user.id,
    )
    db.add(att)
    db.flush()
    audit(db, user, "attachment.upload", "attachment", att.id, ip=client_ip(request))
    db.commit()
    return att


@router.get("/attachments/{attachment_id}")
def download_attachment(
    attachment_id: int,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    att = db.get(Attachment, attachment_id)
    path = Path(get_settings().upload_dir) / att.stored_name if att else None
    if not att or not path.exists():
        raise HTTPException(404, "Attachment not found")
    audit(db, user, "attachment.download", "attachment", att.id, ip=client_ip(request))
    db.commit()
    return FileResponse(
        path,
        media_type=att.content_type,
        filename=att.original_name,
        content_disposition_type="attachment",
    )


@router.delete("/attachments/{attachment_id}", status_code=204)
def delete_attachment(
    attachment_id: int,
    request: Request,
    user: User = Depends(clinician),
    db: Session = Depends(get_db),
):
    att = db.get(Attachment, attachment_id)
    if not att:
        raise HTTPException(404, "Attachment not found")
    (Path(get_settings().upload_dir) / att.stored_name).unlink(missing_ok=True)
    db.delete(att)
    audit(db, user, "attachment.delete", "attachment", attachment_id, ip=client_ip(request))
    db.commit()
