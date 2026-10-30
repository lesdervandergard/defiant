from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import RevokedToken, Role, User
from app.schemas.schemas import (
    AdminUserUpdate,
    LoginIn,
    ProfileUpdate,
    RegisterIn,
    TokenOut,
    UserOut,
)
from app.security.auth import (
    client_ip,
    create_access_token,
    get_current_user,
    get_token_payload,
    require_roles,
)
from app.security.passwords import hash_password, verify_password
from app.services import core
from app.services.audit import audit

router = APIRouter(tags=["auth"])


@router.post("/auth/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    # Self-registration always yields the least-privileged role.
    user = core.create_user(db, body.email, body.full_name, body.password, Role.user)
    audit(db, user, "user.register", "user", user.id, ip=client_ip(request))
    db.commit()
    return user


@router.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    try:
        user = core.authenticate(db, body.email, body.password)
    except HTTPException:
        audit(db, None, "auth.login_failed", "user", None, ip=client_ip(request))
        db.commit()
        raise
    audit(db, user, "auth.login", "user", user.id, ip=client_ip(request))
    db.commit()
    return TokenOut(access_token=create_access_token(user))


@router.post("/auth/logout", status_code=204)
def logout(
    request: Request,
    payload: dict = Depends(get_token_payload),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.merge(
        RevokedToken(
            jti=payload["jti"],
            expires_at=datetime.fromtimestamp(payload["exp"], timezone.utc),
        )
    )
    audit(db, user, "auth.logout", "user", user.id, ip=client_ip(request))
    db.commit()


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/auth/me", response_model=UserOut)
def update_me(
    body: ProfileUpdate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.full_name:
        user.full_name = body.full_name
    if body.password:
        if not body.current_password or not verify_password(
            body.current_password, user.password_hash
        ):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password incorrect")
        user.password_hash = hash_password(body.password)
        audit(db, user, "user.password_change", "user", user.id, ip=client_ip(request))
    db.commit()
    return user


@router.get("/users", response_model=list[UserOut])
def list_users(
    _: User = Depends(require_roles(Role.admin)), db: Session = Depends(get_db)
):
    return db.query(User).order_by(User.id).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def admin_update_user(
    user_id: int,
    body: AdminUserUpdate,
    request: Request,
    admin: User = Depends(require_roles(Role.admin)),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "User not found")
    if target.id == admin.id and (body.role not in (None, Role.admin) or body.is_active is False):
        raise HTTPException(400, "Administrators cannot demote or deactivate themselves")
    if body.role is not None:
        target.role = body.role
    if body.is_active is not None:
        target.is_active = body.is_active
    audit(
        db, admin, "user.admin_update", "user", target.id,
        detail=f"role={target.role.value} active={target.is_active}",
        ip=client_ip(request),
    )
    db.commit()
    return target
