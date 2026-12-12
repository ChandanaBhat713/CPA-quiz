import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.models import AuthSession, EmailVerificationToken, PasswordResetToken, User


PASSWORD_ITERATIONS = 310_000
SESSION_DAYS = 7
PASSWORD_RESET_HOURS = 1
EMAIL_VERIFICATION_HOURS = 24
SUPPORTED_ROLES = {"student", "teacher", "admin"}


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def normalize_username(username: str) -> str:
    return (username or "").strip().casefold()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS,
    )
    return "pbkdf2_sha256$%s$%s$%s" % (
        PASSWORD_ITERATIONS,
        base64.urlsafe_b64encode(salt).decode("ascii"),
        base64.urlsafe_b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, iterations, salt_text, digest_text = encoded.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            int(iterations),
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    session = AuthSession(
        user_id=user.id,
        token_hash=token_digest(token),
        expires_at=utc_now() + timedelta(days=SESSION_DAYS),
    )
    db.add(session)
    db.commit()
    return token


def user_for_token(db: Session, token: str | None) -> User | None:
    if not token:
        return None
    session = (
        db.query(AuthSession)
        .filter(
            AuthSession.token_hash == token_digest(token),
            AuthSession.expires_at > utc_now(),
        )
        .first()
    )
    if not session or not session.user or not session.user.is_active:
        return None
    return session.user


def revoke_session(db: Session, token: str | None) -> None:
    if not token:
        return
    session = db.query(AuthSession).filter(AuthSession.token_hash == token_digest(token)).first()
    if session:
        db.delete(session)
        db.commit()


def revoke_all_sessions(db: Session, user_id: int) -> None:
    db.query(AuthSession).filter(AuthSession.user_id == user_id).delete(synchronize_session=False)
    db.commit()


def _create_one_time_token(db: Session, model, user_id: int, hours: int) -> str:
    db.query(model).filter(model.user_id == user_id, model.used_at.is_(None)).delete(
        synchronize_session=False
    )
    token = secrets.token_urlsafe(32)
    db.add(
        model(
            user_id=user_id,
            token_hash=token_digest(token),
            expires_at=utc_now() + timedelta(hours=hours),
        )
    )
    db.commit()
    return token


def create_password_reset_token(db: Session, user_id: int) -> str:
    return _create_one_time_token(db, PasswordResetToken, user_id, PASSWORD_RESET_HOURS)


def create_email_verification_token(db: Session, user_id: int) -> str:
    return _create_one_time_token(db, EmailVerificationToken, user_id, EMAIL_VERIFICATION_HOURS)
