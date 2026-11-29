from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.import_service import ImportService
from app.repositories.question_repo import QuestionRepository
from app.schemas.schemas import ImportResult, ApiResponse

router = APIRouter(prefix="/api")

@router.post("/import", response_model=ImportResult)
async def import_pdf(
    file: UploadFile = File(...),
    topic: str = Form("ALL"),
    approve: bool = Form(True),
    db: Session = Depends(get_db),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF uploads are supported")
    content = await file.read()
    svc = ImportService(uploads_dir="./uploads")
    result = svc.import_pdf_bytes(file.filename, content, topic)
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
