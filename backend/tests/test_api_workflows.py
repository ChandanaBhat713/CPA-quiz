import asyncio
import io
from pathlib import Path

import pytest
from fastapi import HTTPException, UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.bookmarks import BookmarkCreate, create_bookmark, delete_bookmark, list_bookmarks
from app.api.import_pdf import import_pdf
from app.api.quiz import QuizSubmitPayload, SubmitAnswer, list_attempts, submit_quiz
from app.api.statistics import get_statistics
from app.database import Base
from app.models.models import Question, QuizAttempt, User
from app.repositories.question_repo import QuestionRepository
from app.services.import_service import ImportService


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def make_question(db, question_id_label="A"):
    return QuestionRepository(db).create_question(
        {
            "topic_code": "F1",
            "topic_name": "Financial Reporting",
            "question_text": "Which option is correct?",
            "correct_option": question_id_label,
            "explanation": "The selected option is correct.",
            "parse_status": "approved",
            "options": [
                {"option_label": "A", "option_text": "Option A"},
                {"option_label": "B", "option_text": "Option B"},
            ],
        }
    )


def test_quiz_submission_is_idempotent_and_updates_statistics_once(db):
    question = make_question(db)
    payload = QuizSubmitPayload(
        submission_id="submission-123",
        duration_seconds=42,
        questions=[],
        answers=[SubmitAnswer(question_id=question.id, selected_option="A")],
    )

    first = submit_quiz(payload, db)
    second = submit_quiz(payload, db)

    assert first == second
    assert first["score"] == 1
    assert db.query(type(question)).count() == 1
    assert db.query(QuizAttempt).count() == 1

    stats = QuestionRepository(db).get_question_stats(question.id)
    assert stats.times_seen == 1
    assert stats.times_correct == 1
    assert stats.times_incorrect == 0


def test_bookmarks_are_created_listed_and_deleted(db):
    question = make_question(db)
    payload = BookmarkCreate(question_id=question.id)

    first = create_bookmark(payload, db)
    duplicate = create_bookmark(payload, db)
    listed = list_bookmarks(page=1, per_page=20, q=None, db=db)
    deleted = delete_bookmark(first["id"], db)
    after_delete = list_bookmarks(page=1, per_page=20, q=None, db=db)

    assert first["id"] == duplicate["id"]
    assert listed["total"] == 1
    assert listed["items"][0]["question"]["id"] == question.id
    assert deleted["detail"] == "deleted"
    assert after_delete["total"] == 0


def test_statistics_reflect_submitted_quiz(db):
    question = make_question(db)
    payload = QuizSubmitPayload(
        submission_id="stats-submission",
        answers=[SubmitAnswer(question_id=question.id, selected_option="B")],
    )
    submit_quiz(payload, db)

    result = get_statistics(db)

    assert result["total_questions"] == 1
    assert result["approved_questions"] == 1
    assert result["questions_seen"] == 1
    assert result["questions_remaining"] == 0
    assert result["total_attempts"] == 1
    assert result["accuracy_percent"] == 0


def test_learning_data_is_scoped_to_the_authenticated_user(db):
    from app.api.auth import Credentials, signup
    from app.api.bookmarks import list_bookmarks

    first_user = signup(Credentials(username="first-user", password="secure-pass-123"), db)["user"]
    second_user = signup(Credentials(username="second-user", password="secure-pass-123"), db)["user"]
    first = db.query(User).filter(User.id == first_user["id"]).one()
    second = db.query(User).filter(User.id == second_user["id"]).one()
    question = make_question(db)
    payload = BookmarkCreate(question_id=question.id)

    create_bookmark(payload, db, current_user=first)
    listed_for_first = list_bookmarks(page=1, per_page=20, q=None, db=db, current_user=first)
    listed_for_second = list_bookmarks(page=1, per_page=20, q=None, db=db, current_user=second)

    submit_payload = QuizSubmitPayload(
        submission_id="first-user-submission",
        answers=[SubmitAnswer(question_id=question.id, selected_option="A")],
    )
    submit_quiz(submit_payload, db, current_user=first)
    first_attempts = list_attempts(db, current_user=first)
    second_attempts = list_attempts(db, current_user=second)

    assert listed_for_first["total"] == 1
    assert listed_for_second["total"] == 0
    assert len(first_attempts["items"]) == 1
    assert second_attempts["items"] == []


def test_import_endpoint_rejects_non_pdf(db):
    upload = UploadFile(filename="notes.txt", file=io.BytesIO(b"not a pdf"))

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(import_pdf(file=upload, topic="F1", db=db))

    assert exc_info.value.status_code == 400


def test_import_endpoint_rejects_invalid_pdf_content(db):
    upload = UploadFile(filename="fake.pdf", file=io.BytesIO(b"not a pdf"))

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(import_pdf(file=upload, topic="F1", db=db))

    assert exc_info.value.status_code == 400


def test_upload_path_is_generated_inside_upload_directory(tmp_path):
    service = ImportService(str(tmp_path))

    destination = service._safe_upload_path("..\\..\\outside.pdf")

    assert destination.parent == tmp_path.resolve()
    assert destination.name.endswith("-outside.pdf")


def test_malformed_pdf_is_removed_after_parse_failure(tmp_path):
    service = ImportService(str(tmp_path))

    with pytest.raises(ValueError):
        service.import_pdf_bytes("malformed.pdf", b"%PDF-1.7\nnot a real pdf", "F1")

    assert list(tmp_path.iterdir()) == []


def test_import_endpoint_approves_valid_questions_for_immediate_quizzing(db):
    sample = (
        Path(__file__).parent.parent
        / "uploads"
        / "M1 Balance Sheet, Income Statement, and Comprehensive Income - Answers.pdf"
    )
    if not sample.exists():
        pytest.skip("Sample PDF not found")

    upload = UploadFile(filename=sample.name, file=io.BytesIO(sample.read_bytes()))
    result = asyncio.run(import_pdf(file=upload, topic="F1", approve=True, db=db))

    assert result["questions_imported"] > 0
    assert result["approved_questions"] == result["questions_imported"]
    assert db.query(Question).filter(Question.parse_status == "approved").count() == result["questions_imported"]

    duplicate_upload = UploadFile(filename=sample.name, file=io.BytesIO(sample.read_bytes()))
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(import_pdf(file=duplicate_upload, topic="F1", approve=True, db=db))

    assert exc_info.value.status_code == 409
    assert db.query(Question).count() == result["questions_imported"]
