import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.auth import (
    Credentials,
    EmailTokenRequest,
    PasswordChange,
    PasswordConfirmation,
    PasswordReset,
    PasswordResetRequest,
    RoleUpdate,
    login,
    change_password,
    confirm_email_verification,
    deactivate_account,
    forgot_password,
    request_email_verification,
    reset_password,
    signup,
    update_user_role,
)
from app.auth import require_roles
from app.database import Base
from app.models.models import User
from app.services.auth_service import user_for_token, verify_password


def make_db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return engine, sessionmaker(bind=engine)()


def test_signup_hashes_password_and_defaults_to_student():
    engine, db = make_db()
    try:
        result = signup(Credentials(username="Learner_1", password="secure-pass-123"), db)
        user = db.query(User).one()

        assert result["user"]["role"] == "student"
        assert user.username == "learner_1"
        assert user.password_hash != "secure-pass-123"
        assert verify_password("secure-pass-123", user.password_hash)
        assert user_for_token(db, result["access_token"]).id == user.id
    finally:
        db.close()
        engine.dispose()


def test_login_rejects_wrong_password_and_returns_session():
    engine, db = make_db()
    try:
        signup(Credentials(username="student", password="secure-pass-123"), db)
        with pytest.raises(HTTPException) as exc_info:
            login(Credentials(username="student", password="wrong-pass"), db)
        assert exc_info.value.status_code == 401
        result = login(Credentials(username="student", password="secure-pass-123"), db)
        assert result["user"]["role"] == "student"
    finally:
        db.close()
        engine.dispose()


def test_admin_can_promote_student_to_teacher():
    engine, db = make_db()
    try:
        admin_result = signup(Credentials(username="admin", password="secure-pass-123"), db)
        admin = db.query(User).filter(User.username == "admin").one()
        admin.role = "admin"
        db.commit()
        student_result = signup(Credentials(username="student", password="secure-pass-123"), db)
        student = db.query(User).filter(User.username == "student").one()

        updated = update_user_role(student.id, RoleUpdate(role="teacher"), admin, db)

        assert updated["role"] == "teacher"
        assert student_result["user"]["role"] == "student"
        assert admin_result["user"]["role"] == "student"
    finally:
        db.close()
        engine.dispose()


def test_student_role_is_rejected_by_teacher_only_dependency():
    engine, db = make_db()
    try:
        signup(Credentials(username="student", password="secure-pass-123"), db)
        student = db.query(User).filter(User.username == "student").one()

        with pytest.raises(HTTPException) as exc_info:
            require_roles("teacher", "admin")(student)

        assert exc_info.value.status_code == 403
    finally:
        db.close()
        engine.dispose()


def test_password_change_reset_and_session_revocation():
    engine, db = make_db()
    try:
        signup(Credentials(username="secure-user", password="old-pass-123"), db)
        user = db.query(User).filter(User.username == "secure-user").one()
        change_password(
            PasswordChange(current_password="old-pass-123", new_password="new-pass-123"),
            user,
            db,
        )

        with pytest.raises(HTTPException):
            login(Credentials(username="secure-user", password="old-pass-123"), db)
        assert login(Credentials(username="secure-user", password="new-pass-123"), db)["user"]["id"] == user.id

        reset_request = forgot_password(PasswordResetRequest(username="secure-user"), db)
        reset_password(PasswordReset(token=reset_request["development_reset_token"], new_password="reset-pass-123"), db)
        with pytest.raises(HTTPException):
            login(Credentials(username="secure-user", password="new-pass-123"), db)
        assert login(Credentials(username="secure-user", password="reset-pass-123"), db)["user"]["id"] == user.id
    finally:
        db.close()
        engine.dispose()


def test_optional_email_verification_and_deactivation():
    engine, db = make_db()
    try:
        signup_result = signup(
            Credentials(username="email-user", password="secure-pass-123"),
            db,
        )
        user = db.query(User).filter(User.username == "email-user").one()
        user.email = "email-user@example.com"
        db.commit()
        token_result = request_email_verification(user, db)
        confirm_email_verification(EmailTokenRequest(token=token_result["development_verification_token"]), db)
        db.refresh(user)
        assert user.email_verified is True

        deactivate_account(
            PasswordConfirmation(password="secure-pass-123"),
            user,
            db,
        )
        with pytest.raises(HTTPException):
            login(Credentials(username="email-user", password="secure-pass-123"), db)
        assert signup_result["user"]["role"] == "student"
    finally:
        db.close()
        engine.dispose()
