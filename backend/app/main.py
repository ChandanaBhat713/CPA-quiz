import os

from dotenv import load_dotenv
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from app.api import admin, auth, bookmarks, import_pdf, questions, quiz as quiz_api, statistics
from app.auth import get_current_user
from app.database import Base, engine


Base.metadata.create_all(bind=engine)


def _cors_origins() -> list[str]:
    configured = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "").split(",")
        if origin.strip()
    ]
    environment = os.getenv("APP_ENV", "development").lower()
    if environment == "production":
        if not configured or "*" in configured:
            raise RuntimeError(
                "Set CORS_ORIGINS to explicit trusted origins in production."
            )
        return configured
    return configured or ["http://localhost:5173", "http://127.0.0.1:5173"]


app = FastAPI(title="CPA Quiz Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(import_pdf.router)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(quiz_api.router)
app.include_router(bookmarks.router)
app.include_router(statistics.router)
app.include_router(questions.router)


@app.get("/api/topics")
def get_topics(_user=Depends(get_current_user)):
    from sqlalchemy import func

    from app.models.models import Question
    from app.services.topic_catalog import TOPICS
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        return [
            {
                "code": code,
                "name": name,
                "count": int(
                    db.query(func.count(Question.id))
                    .filter(
                        Question.topic_code == code,
                        Question.parse_status == "approved",
                    )
                    .scalar()
                    or 0
                ),
            }
            for code, name in TOPICS.items()
        ]
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok"}
