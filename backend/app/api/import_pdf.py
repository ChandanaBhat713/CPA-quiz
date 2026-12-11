import hashlib

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.import_service import ImportService, MAX_PDF_BYTES
from app.repositories.question_repo import QuestionRepository
from app.schemas.schemas import ImportResult, ApiResponse
from app.models.models import Question

router = APIRouter(prefix="/api")

@router.post("/import", response_model=ImportResult)
async def import_pdf(
    file: UploadFile = File(...),
    topic: str = Form("ALL"),
    approve: bool = Form(True),
    db: Session = Depends(get_db),
):
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF uploads are supported")
    content = await file.read(MAX_PDF_BYTES + 1)
    if len(content) > MAX_PDF_BYTES:
        raise HTTPException(status_code=400, detail=f"PDF files must be {MAX_PDF_BYTES // (1024 * 1024)} MB or smaller")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid PDF")
    source_hash = hashlib.sha256(content).hexdigest()
    if db.query(Question.id).filter(Question.source_hash == source_hash).first():
        raise HTTPException(status_code=409, detail="This PDF has already been imported.")
    svc = ImportService(uploads_dir="./uploads")
    try:
        result = svc.import_pdf_bytes(filename, content, topic)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc) or "The PDF could not be parsed") from exc
    # result contains 'items' list with parsed questions
    repo = QuestionRepository(db)
    count = 0
    approved = 0
    pending = 0
    for item in result.get("items", []):
        try:
            if approve and item.get("parse_status") != "invalid":
                item["parse_status"] = "approved"
            repo.create_question(item)
            count += 1
            if item.get("parse_status") == "approved":
                approved += 1
            else:
                pending += 1
        except Exception:
            db.rollback()
            continue
    return {
        "questions_imported": count,
        "topic": result.get("topic"),
        "approved_questions": approved,
        "pending_questions": pending,
    }
