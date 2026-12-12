import os
import re

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import bearer_scheme, get_current_user, require_admin
from app.database import get_db
from app.models.models import EmailVerificationToken, PasswordResetToken, User
from app.services.auth_service import (
    SUPPORTED_ROLES,
    create_session,
    create_email_verification_token,
    create_password_reset_token,
    hash_password,
    normalize_username,
    revoke_all_sessions,
    revoke_session,
    token_digest,
    utc_now,
    verify_password,
)


router = APIRouter(prefix="/api/auth")
USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,63}$")


class Credentials(BaseModel):
    username: str
    password: str


class SignupRequest(Credentials):
    email: str | None = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


class PasswordResetRequest(BaseModel):
    username: str


class PasswordReset(BaseModel):
    token: str
    new_password: str


class PasswordConfirmation(BaseModel):
    password: str


class AccountStatus(BaseModel):
    is_active: bool


class EmailTokenRequest(BaseModel):
    token: str


class RoleUpdate(BaseModel):
    role: str


def user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "email": user.email,
        "email_verified": bool(user.email_verified),
        "is_active": bool(user.is_active),
        "created_at": user.created_at,
    }


def validate_credentials(payload: Credentials) -> str:
    username = normalize_username(payload.username)
    if not USERNAME_RE.fullmatch(username):
        raise HTTPException(
            status_code=400,
            detail="Username must be 3-64 characters and use letters, numbers, dots, dashes, or underscores.",
        )
    if len(payload.password) < 8 or len(payload.password) > 128:
        raise HTTPException(status_code=400, detail="Password must be 8-128 characters long.")
    return username


@router.post("/signup")
def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    username = validate_credentials(payload)
    email = (getattr(payload, "email", None) or "").strip().casefold() or None
    if email and not re.fullmatch(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    if db.query(User.id).filter(User.username == username).first():
        raise HTTPException(status_code=409, detail="That username is already in use.")
    if email and db.query(User.id).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="That email address is already in use.")

    user = User(
        username=username,
        email=email,
        password_hash=hash_password(payload.password),
        role="student",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_session(db, user)
    return {"access_token": token, "token_type": "bearer", "user": user_payload(user)}


@router.post("/login")
def login(payload: Credentials, db: Session = Depends(get_db)):
    username = normalize_username(payload.username)
    user = db.query(User).filter(User.username == username).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    token = create_session(db, user)
    return {"access_token": token, "token_type": "bearer", "user": user_payload(user)}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_payload(user)


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    revoke_session(db, credentials.credentials if credentials else None)
    return {"detail": "Signed out."}


@router.post("/change-password")
def change_password(
    payload: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    validate_credentials(Credentials(username=current_user.username, password=payload.new_password))
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    revoke_all_sessions(db, current_user.id)
    token = create_session(db, current_user)
    return {"access_token": token, "token_type": "bearer", "user": user_payload(current_user)}


@router.post("/sessions/revoke-all")
def revoke_all(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    revoke_all_sessions(db, current_user.id)
    return {"detail": "All sessions have been revoked."}


@router.post("/forgot-password")
def forgot_password(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    response = {"detail": "If the account exists, password reset instructions have been created."}
    user = db.query(User).filter(User.username == normalize_username(payload.username)).first()
    if not user or not user.is_active:
        return response
    token = create_password_reset_token(db, user.id)
    if os.getenv("APP_ENV", "development").lower() != "production":
        response["development_reset_token"] = token
    return response


@router.post("/reset-password")
def reset_password(payload: PasswordReset, db: Session = Depends(get_db)):
    if len(payload.new_password) < 8 or len(payload.new_password) > 128:
        raise HTTPException(status_code=400, detail="Password must be 8-128 characters long.")
    reset = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.token_hash == token_digest(payload.token),
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > utc_now(),
        )
        .first()
    )
    if not reset or not reset.user or not reset.user.is_active:
        raise HTTPException(status_code=400, detail="This password reset link is invalid or expired.")
    reset.user.password_hash = hash_password(payload.new_password)
    reset.used_at = utc_now()
    db.commit()
    revoke_all_sessions(db, reset.user_id)
    return {"detail": "Password reset successfully. Please sign in again."}


@router.post("/email-verification/request")
def request_email_verification(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not current_user.email:
        raise HTTPException(status_code=400, detail="Add an email address before requesting verification.")
    if current_user.email_verified:
        return {"detail": "Email address is already verified."}
    token = create_email_verification_token(db, current_user.id)
    response = {"detail": "Verification instructions have been created."}
    if os.getenv("APP_ENV", "development").lower() != "production":
        response["development_verification_token"] = token
    return response


@router.post("/email-verification/confirm")
def confirm_email_verification(payload: EmailTokenRequest, db: Session = Depends(get_db)):
    verification = (
        db.query(EmailVerificationToken)
        .filter(
            EmailVerificationToken.token_hash == token_digest(payload.token),
            EmailVerificationToken.used_at.is_(None),
            EmailVerificationToken.expires_at > utc_now(),
        )
        .first()
    )
    if not verification or not verification.user:
        raise HTTPException(status_code=400, detail="This verification link is invalid or expired.")
    verification.user.email_verified = True
    verification.used_at = utc_now()
    db.commit()
    return {"detail": "Email address verified."}


@router.post("/deactivate")
def deactivate_account(
    payload: PasswordConfirmation,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Password is incorrect.")
    current_user.is_active = False
    db.commit()
    revoke_all_sessions(db, current_user.id)
    return {"detail": "Account deactivated."}


@router.get("/users")
def list_users(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.username.asc()).all()
    return {"items": [user_payload(user) for user in users]}


@router.patch("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    payload: RoleUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    role = normalize_username(payload.role)
    if role not in SUPPORTED_ROLES or role == "admin":
        raise HTTPException(status_code=400, detail="Only Student or Teacher roles can be assigned here.")
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot change your own administrator role.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.role == "admin":
        raise HTTPException(status_code=400, detail="Administrator roles cannot be changed here.")
    user.role = role
    db.commit()
    db.refresh(user)
    return user_payload(user)


@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: int,
    payload: AccountStatus,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if user_id == current_user.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own administrator account.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.is_active = payload.is_active
    db.commit()
    if not user.is_active:
        revoke_all_sessions(db, user.id)
    db.refresh(user)
    return user_payload(user)
