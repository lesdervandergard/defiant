from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import Priority, RecordCategory, Role
from app.security.passwords import validate_password_strength


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---- auth / users ----
class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str

    @field_validator("password")
    @classmethod
    def _pw(cls, v: str) -> str:
        return validate_password_strength(v)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(ORM):
    id: int
    email: str
    full_name: str
    role: Role
    is_active: bool
    created_at: datetime


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    password: str | None = None
    current_password: str | None = None

    @field_validator("password")
    @classmethod
    def _pw(cls, v: str | None) -> str | None:
        return validate_password_strength(v) if v is not None else v


class AdminUserUpdate(BaseModel):
    role: Role | None = None
    is_active: bool | None = None


# ---- patients ----
class PatientBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    date_of_birth: date
    gender: str = Field(pattern="^(female|male|other|unknown)$")
    phone: str | None = Field(default=None, max_length=30, pattern=r"^[0-9+()\-\s.]*$")
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=300)
    medical_history: str | None = Field(default=None, max_length=5000)
    status: str = Field(default="active", pattern="^(active|inactive|discharged)$")

    @field_validator("date_of_birth")
    @classmethod
    def _dob(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Date of birth cannot be in the future")
        return v


class PatientCreate(PatientBase):
    pass


class PatientUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, pattern="^(female|male|other|unknown)$")
    phone: str | None = Field(default=None, max_length=30, pattern=r"^[0-9+()\-\s.]*$")
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=300)
    medical_history: str | None = Field(default=None, max_length=5000)
    status: str | None = Field(default=None, pattern="^(active|inactive|discharged)$")


class PatientOut(ORM, PatientBase):
    id: int
    mrn: str
    created_at: datetime
    updated_at: datetime


class PatientPage(BaseModel):
    items: list[PatientOut]
    total: int
    page: int
    page_size: int


# ---- records ----
class RecordCreate(BaseModel):
    category: RecordCategory
    priority: Priority = Priority.routine
    title: str = Field(min_length=2, max_length=200)
    content: str | None = Field(default=None, max_length=10000)


class RecordUpdate(BaseModel):
    category: RecordCategory | None = None
    priority: Priority | None = None
    title: str | None = Field(default=None, min_length=2, max_length=200)
    content: str | None = Field(default=None, max_length=10000)


class AttachmentOut(ORM):
    id: int
    original_name: str
    content_type: str
    size_bytes: int
    created_at: datetime


class RecordOut(ORM):
    id: int
    patient_id: int
    category: RecordCategory
    priority: Priority
    title: str
    content: str | None
    author_id: int | None
    created_at: datetime
    updated_at: datetime
    attachments: list[AttachmentOut] = []


# ---- misc ----
class NotificationOut(ORM):
    id: int
    message: str
    level: str
    is_read: bool
    created_at: datetime


class AuditOut(ORM):
    id: int
    user_id: int | None
    action: str
    resource_type: str | None
    resource_id: str | None
    detail: str | None
    ip_address: str | None
    created_at: datetime
