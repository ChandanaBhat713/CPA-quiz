from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.repositories.question_repo import QuestionRepository
from app.services.topic_catalog import topic_name_for_code
from app.auth import get_current_user
from app.models.models import User
from pydantic import BaseModel

router = APIRouter(prefix="/api/bookmarks", dependencies=[Depends(get_current_user)])

class BookmarkCreate(BaseModel):
    question_id: int

@router.post("", status_code=201)
def create_bookmark(payload: BookmarkCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = QuestionRepository(db)
    user_id = getattr(current_user, "id", None)
    q = repo.get_question(payload.question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    b = repo.create_bookmark(payload.question_id, user_id=user_id)
    return {"id": b.id, "question_id": b.question_id}

@router.get("")
def list_bookmarks(page: int = 1, per_page: int = 20, q: str | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = QuestionRepository(db)
    bookmarks, total = repo.list_bookmarks_paginated(page=page, per_page=per_page, q=q, user_id=getattr(current_user, "id", None))
    results = []
    for b in bookmarks:
        qobj = repo.get_question(b.question_id)
        if not qobj:
            continue
        results.append({
            'id': b.id,
            'question_id': b.question_id,
            'question': {
                'id': qobj.id,
                'question_text': qobj.question_text,
                'options': [{'option_label': o.option_label, 'option_text': o.option_text} for o in qobj.options],
                'correct_option': qobj.correct_option,
                'explanation': qobj.explanation,
                'topic_code': qobj.topic_code,
                'topic_name': topic_name_for_code(qobj.topic_code, qobj.topic_name),
                'source_pdf': qobj.source_pdf,
                'pdf_page': qobj.pdf_page,
            }
        })

    total_pages = (total + per_page - 1) // per_page if per_page > 0 else 1
    return {
        'items': results,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': total_pages,
    }

@router.delete("/{id}")
def delete_bookmark(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = QuestionRepository(db)
    ok = repo.delete_bookmark(id, user_id=getattr(current_user, "id", None))
    if not ok:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    return {"detail": "deleted"}
