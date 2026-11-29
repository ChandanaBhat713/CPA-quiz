import pytest
from pathlib import Path

# require PyMuPDF for integration test; skip if not installed
try:
    try:
        import pymupdf as fitz  # noqa: F401
    except ImportError:
        import fitz  # noqa: F401
except Exception:
    pytest.skip("PyMuPDF (fitz) not installed; skipping integration PDF test", allow_module_level=True)

from app.services.import_service import ImportService
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.repositories.question_repo import QuestionRepository


def test_integration_import_real_pdf(tmp_path):
    sample = Path(__file__).parent.parent / "uploads" / "M1 Balance Sheet, Income Statement, and Comprehensive Income - Answers.pdf"
    if not sample.exists():
        pytest.skip(f"Sample PDF not found at {sample}")

    content = sample.read_bytes()

    # use isolated uploads dir for the import run
    uploads = tmp_path / "uploads"
    svc = ImportService(uploads_dir=str(uploads))

    res = svc.import_pdf_bytes(sample.name, content, topic_code="F1")
    assert isinstance(res, dict)
    items = res.get("items", [])
    assert len(items) > 0, "Parser returned no items"

    # persist parsed items into an in-memory DB and verify counts
    engine = create_engine('sqlite:///:memory:', connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    repo = QuestionRepository(db)
    for item in items:
        repo.create_question(item)

    stats = repo.get_statistics()
    assert stats['total_questions'] == len(items)
