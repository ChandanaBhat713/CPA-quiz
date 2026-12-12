import hashlib

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from app.auth import require_teacher_or_admin
from app.models.models import ImportBatch, Question, User
from app.database import get_db
from app.services.import_service import ImportService, MAX_PDF_BYTES
from app.repositories.question_repo import QuestionRepository
from app.schemas.schemas import ImportResult, ApiResponse
from app.services.topic_catalog import topic_name_for_code

router = APIRouter(prefix="/api")

@router.post("/import", response_model=ImportResult)
async def import_pdf(
    file: UploadFile = File(...),
    topic: str = Form("ALL"),
    approve: bool = Form(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_teacher_or_admin),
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
    user_id = getattr(current_user, "id", None)
    existing_batch = db.query(ImportBatch).filter(ImportBatch.source_hash == source_hash).first()
    if (existing_batch and existing_batch.status in {"processing", "completed"}) or db.query(Question.id).filter(Question.source_hash == source_hash).first():
        raise HTTPException(status_code=409, detail="This PDF has already been imported.")
    if existing_batch:
        batch = existing_batch
        batch.filename = filename
        batch.topic_code = topic
        batch.topic_name = topic_name_for_code(topic)
        batch.uploaded_by = user_id
        batch.status = "processing"
        batch.error_message = None
    else:
        batch = ImportBatch(
            source_hash=source_hash,
            filename=filename,
            topic_code=topic,
            topic_name=topic_name_for_code(topic),
            uploaded_by=user_id,
            status="processing",
        )
        db.add(batch)
    db.commit()
    db.refresh(batch)
    svc = ImportService(uploads_dir="./uploads")
    try:
        result = svc.import_pdf_bytes(filename, content, topic)
    except (ValueError, RuntimeError) as exc:
        batch.status = "failed"
        batch.error_message = str(exc)
        db.commit()
        raise HTTPException(status_code=400, detail=str(exc) or "The PDF could not be parsed") from exc
    # result contains 'items' list with parsed questions
    repo = QuestionRepository(db)
    count = 0
    approved = 0
    pending = 0
    invalid_items = []
    for item in result.get("items", []):
        try:
            item["import_batch_id"] = batch.id
            item["question_text"] = item.get("question_text") or "[Question text could not be extracted]"
            item["correct_option"] = item.get("correct_option") or ""
            if item.get("parse_status") == "invalid":
                invalid_items.append(
                    {
                        "question_text": item.get("question_text") or "",
                        "pdf_page": item.get("pdf_page"),
                        "parse_error": item.get("parse_error") or "Question requires review.",
                    }
                )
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
    batch.total_questions = count
    batch.approved_questions = approved
    batch.invalid_questions = len(invalid_items)
    batch.status = "completed"
    db.commit()
    return {
        "questions_imported": count,
        "topic": result.get("topic"),
        "approved_questions": approved,
        "pending_questions": pending,
        "invalid_questions": len(invalid_items),
        "import_id": batch.id,
        "invalid_items": invalid_items,
    }


@router.get("/import/history")
def import_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_teacher_or_admin),
):
    query = db.query(ImportBatch).order_by(ImportBatch.created_at.desc())
    if current_user.role != "admin":
        query = query.filter(ImportBatch.uploaded_by == current_user.id)
    return {
        "items": [
            {
                "id": item.id,
                "filename": item.filename,
                "topic": item.topic_name,
                "status": item.status,
                "total_questions": item.total_questions,
                "approved_questions": item.approved_questions,
                "invalid_questions": item.invalid_questions,
                "error_message": item.error_message,
                "created_at": item.created_at,
            }
            for item in query.limit(100).all()
        ]
    }


@router.get("/import/{import_id}/invalid")
def import_invalid_questions(
    import_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_teacher_or_admin),
):
    batch = db.query(ImportBatch).filter(ImportBatch.id == import_id).first()
    if not batch or (current_user.role != "admin" and batch.uploaded_by != current_user.id):
        raise HTTPException(status_code=404, detail="Import batch not found.")
    questions = (
        db.query(Question)
        .filter(Question.import_batch_id == import_id, Question.parse_status == "invalid")
        .order_by(Question.id.asc())
        .all()
    )
    return {
        "items": [
            {
                "id": question.id,
                "question_text": question.question_text,
                "options": [
                    {"option_label": option.option_label, "option_text": option.option_text}
                    for option in question.options
                ],
                "correct_option": question.correct_option,
                "explanation": question.explanation,
                "pdf_page": question.pdf_page,
                "parse_error": question.parse_error,
            }
            for question in questions
        ]
    }
