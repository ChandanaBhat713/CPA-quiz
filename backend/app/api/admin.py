from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.repositories.question_repo import QuestionRepository
from app.schemas.schemas import ApiResponse
import os
from typing import Optional
from fastapi import Query
from app.auth import require_admin

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])

@router.get("/imports")
def list_imports(db: Session = Depends(get_db)):
    repo = QuestionRepository(db)
    return repo.list_pending_imports()

@router.get("/imports/{source_pdf:path}")
def get_import_items(source_pdf: str, db: Session = Depends(get_db)):
    repo = QuestionRepository(db)
    items = repo.get_questions_by_source(source_pdf)
    return items


@router.get("/imports_by")
def get_import_items_by(source: str = Query(...), db: Session = Depends(get_db)):
    """Fetch import items by source using a query param. Tries several normalizations to
    match stored `source_pdf` values (basename, with/without leading ./, backslash vs slash).
    This avoids brittle path-encoding issues when source contains slashes or backslashes.
    """
    repo = QuestionRepository(db)
    # try variants
    candidates = []
    try:
        candidates.append(source)
        candidates.append(os.path.basename(source))
        # strip leading ./ if present
        if source.startswith("./"):
            candidates.append(source[2:])
        else:
            candidates.append("./" + source)
        # normalize slashes
        candidates.append(source.replace("/", "\\"))
        candidates.append(source.replace("\\", "/"))
    except Exception:
        candidates = [source]

    for c in candidates:
        items = repo.get_questions_by_source(c)
        if items and len(items) > 0:
            return items

    # default: return empty list (404 was causing frontend issues)
    return []

@router.put("/question/{id}")
def update_question(id: int, payload: dict, db: Session = Depends(get_db)):
    repo = QuestionRepository(db)
    q = repo.update_question(id, payload)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    return q

@router.delete("/question/{id}")
def delete_question(id: int, db: Session = Depends(get_db)):
    repo = QuestionRepository(db)
    ok = repo.delete_question(id)
    if not ok:
        raise HTTPException(status_code=404, detail="Question not found")
    return {"detail": "deleted"}

@router.post("/reset-history", response_model=ApiResponse)
def reset_history(db: Session = Depends(get_db)):
    repo = QuestionRepository(db)
    count = repo.reset_history()
    return {"detail": f"reset {count} questions"}


@router.post("/approve/{id}")
def approve_question(id: int, db: Session = Depends(get_db)):
    repo = QuestionRepository(db)
    ok = repo.approve_question(id)
    if not ok:
        raise HTTPException(status_code=404, detail="Question not found")
    return {"detail": "approved"}


@router.post("/approve-source/{source_pdf:path}")
def approve_source(source_pdf: str, db: Session = Depends(get_db)):
    repo = QuestionRepository(db)
    # Attempt to match several normalized variants of the provided source_pdf
    candidates = []
    try:
        candidates.append(source_pdf)
        candidates.append(os.path.basename(source_pdf))
        if source_pdf.startswith("./"):
            candidates.append(source_pdf[2:])
        else:
            candidates.append("./" + source_pdf)
        candidates.append(source_pdf.replace("/", "\\"))
        candidates.append(source_pdf.replace("\\", "/"))
    except Exception:
        candidates = [source_pdf]

    # try approving using all candidates in one go (repository handles list inputs)
    count = repo.approve_by_source(candidates)
    return {"detail": f"approved {count} questions"}
