from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.quiz_service import QuizService
from app.auth import get_current_user
from app.models.models import User
import json
from pydantic import BaseModel
from typing import Dict, List, Literal
from typing import Optional

router = APIRouter(prefix="/api/quiz", dependencies=[Depends(get_current_user)])

QuizCategory = Literal["all", "attempted", "unattempted", "incorrect", "unattempted_or_incorrect"]

class QuizRequest(BaseModel):
    count: int = 10

class SubmitAnswer(BaseModel):
    question_id: int
    selected_option: str

class QuizSubmitPayload(BaseModel):
    answers: List[SubmitAnswer]
    duration_seconds: int = 0
    submission_id: Optional[str] = None
    # optional questions snapshot (client should send questions to allow review/retake)
    questions: List[Dict] | None = None

@router.get("/topic/{topic_code}")
def topic_quiz(topic_code: str, count: int = 10, category: QuizCategory = "all", db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    user_id = getattr(current_user, "id", None)
    svc = QuizService(db)
    result = svc.generate_topic_quiz(topic_code, count, category, user_id=user_id)
    # result: {questions, count, exhausted}
    return result

@router.get("/random")
def random_quiz(count: int = 10, category: QuizCategory = "all", db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    user_id = getattr(current_user, "id", None)
    svc = QuizService(db)
    result = svc.generate_random_quiz(count, category, user_id=user_id)
    return result

@router.post("/submit")
def submit_quiz(payload: QuizSubmitPayload, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = QuizService(db).repo
    user_id = getattr(current_user, "id", None)

    # The client sends one stable id for a quiz submission. Returning the
    # original result makes retries safe and prevents duplicate attempts/stats.
    existing = repo.get_quiz_attempt_by_submission_id(payload.submission_id, user_id=user_id)
    if existing:
        return {
            "attempt_id": existing.id,
            "score": existing.score,
            "total": existing.total_questions,
            "percentage": existing.percentage,
        }

    total = len(payload.answers)
    correct = 0
    for ans in payload.answers:
        q = repo.get_question(ans.question_id)
        if not q:
            continue
        if q.correct_option and q.correct_option.upper() == ans.selected_option.upper():
            correct += 1
            repo.upsert_question_stat(q.id, seen_inc=1, correct_inc=1, user_id=user_id)
        else:
            repo.upsert_question_stat(q.id, seen_inc=1, incorrect_inc=1, user_id=user_id)
    percentage = (correct / total * 100) if total > 0 else 0
    # store payload (questions + answers) with attempt
    stored_payload = None
    try:
        answers = [
            ans.model_dump() if hasattr(ans, "model_dump") else ans.dict()
            for ans in payload.answers
        ]
        stored_payload = json.dumps({"answers": answers, "questions": payload.questions or []})
    except Exception:
        stored_payload = None

    attempt = repo.create_quiz_attempt(
        score=correct,
        total_questions=total,
        percentage=percentage,
        duration_seconds=payload.duration_seconds,
        submission_id=payload.submission_id,
        user_id=user_id,
    )
    # persist payload in separate table (non-fatal)
    try:
        if stored_payload:
            repo.save_attempt_payload(attempt.id, stored_payload)
    except Exception:
        pass

    # mark questions as seen now that the quiz has been submitted
    try:
        ids = [ans.question_id for ans in payload.answers]
        if ids:
            repo.mark_questions_seen(ids, user_id=user_id)
    except Exception:
        # non-fatal if marking fails
        pass

    return {"attempt_id": attempt.id, "score": correct, "total": total, "percentage": percentage}


@router.get("/attempts")
def list_attempts(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = QuizService(db).repo
    user_id = getattr(current_user, "id", None)
    from app.models.models import QuizAttempt, QuizAttemptPayload
    items = []
    try:
        rows = (
            repo.db.query(QuizAttempt)
            .filter(QuizAttempt.user_id == user_id)
            .order_by(QuizAttempt.created_at.desc())
            .all()
        )
        for a in rows:
            try:
                p = repo.db.query(QuizAttemptPayload).filter(QuizAttemptPayload.attempt_id == a.id).one_or_none()
                pl = json.loads(p.payload) if p and p.payload else None
            except Exception:
                pl = None
            items.append({
                "id": a.id,
                "score": a.score,
                "total_questions": a.total_questions,
                "percentage": a.percentage,
                "duration_seconds": a.duration_seconds,
                "created_at": a.created_at,
                "payload": pl,
            })
    except Exception:
        # return empty list on error rather than raising
        items = []
    return {"items": items}

@router.get("/review/{attempt_id}")
def review_attempt(attempt_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = QuizService(db).repo
    user_id = getattr(current_user, "id", None)
    attempt = repo.get_quiz_attempt(attempt_id, user_id=user_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")
    # include parsed payload
    from app.models.models import QuizAttemptPayload
    try:
        p = repo.db.query(QuizAttemptPayload).filter(QuizAttemptPayload.attempt_id == attempt.id).one_or_none()
        payload = json.loads(p.payload) if p and p.payload else None
    except Exception:
        payload = None
    return {
        "id": attempt.id,
        "score": attempt.score,
        "total_questions": attempt.total_questions,
        "percentage": attempt.percentage,
        "duration_seconds": attempt.duration_seconds,
        "created_at": attempt.created_at,
        "payload": payload,
    }
