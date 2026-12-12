import argparse
import os
import secrets
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal
from app.models.models import Bookmark, QuestionStat, QuizAttempt, User
from app.services.auth_service import hash_password, normalize_username


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or update the local administrator account.")
    parser.add_argument("--username", default=os.getenv("ADMIN_USERNAME", "admin"))
    parser.add_argument("--password", default=os.getenv("ADMIN_PASSWORD"))
    parser.add_argument("--email", default=os.getenv("ADMIN_EMAIL"))
    args = parser.parse_args()

    username = normalize_username(args.username)
    password = args.password or secrets.token_urlsafe(18)
    if len(password) < 8:
        raise SystemExit("Admin password must be at least 8 characters.")

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == username).first()
        if user:
            user.role = "admin"
            user.is_active = True
            user.password_hash = hash_password(password)
            if args.email:
                user.email = args.email.strip().casefold()
        else:
            user = User(
                username=username,
                password_hash=hash_password(password),
                role="admin",
                is_active=True,
                email=args.email.strip().casefold() if args.email else None,
            )
            db.add(user)
        db.commit()
        db.refresh(user)
        # Preserve pre-auth learning data by assigning legacy rows to the initial admin.
        db.query(Bookmark).filter(Bookmark.user_id.is_(None)).update(
            {Bookmark.user_id: user.id}, synchronize_session=False
        )
        db.query(QuizAttempt).filter(QuizAttempt.user_id.is_(None)).update(
            {QuizAttempt.user_id: user.id}, synchronize_session=False
        )
        db.query(QuestionStat).filter(QuestionStat.user_id.is_(None)).update(
            {QuestionStat.user_id: user.id}, synchronize_session=False
        )
        db.commit()
        print("Admin username: " + username)
        print("Admin password: " + password)
    finally:
        db.close()


if __name__ == "__main__":
    main()
