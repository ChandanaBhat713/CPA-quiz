from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Literal
from app.database import get_db
from app.repositories.question_repo import QuestionRepository
from app.auth import get_current_user
from app.models.models import User

router = APIRouter(prefix="/api", dependencies=[Depends(get_current_user)])

QuestionCategory = Literal["all", "attempted", "unattempted", "incorrect", "unattempted_or_incorrect"]


@router.get("/questions")
def list_questions(
    category: QuestionCategory = "all",
    search: str | None = None,
    page: int = 1,
    per_page: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = QuestionRepository(db)
    user_id = getattr(current_user, "id", None)
    page = max(1, page)
    per_page = min(100, max(1, per_page))
    if search and search.strip():
        items, total, match_type = repo.search_questions_page(search, category, page, per_page, user_id=user_id)
    else:
        items, total = repo.list_questions_by_category_page(category, page, per_page, user_id=user_id)
        match_type = "none"
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, total_pages)
    return {
        "items": items,
        "total": total,
        "category": category,
        "search": search.strip() if search else None,
        "match_type": match_type,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
    }


@router.get("/questions/{id}")
def get_question(id: int, db: Session = Depends(get_db)):
    repo = QuestionRepository(db)
    q = repo.get_question(id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    return {
        'id': q.id,
        'question_text': q.question_text,
        'options': [{'option_label': o.option_label, 'option_text': o.option_text} for o in q.options],
        'correct_option': q.correct_option,
        'explanation': q.explanation,
        'source_pdf': q.source_pdf,
        'pdf_page': q.pdf_page,
    }
