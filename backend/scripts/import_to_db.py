from pathlib import Path
try:
    import fitz  # noqa: F401
except ModuleNotFoundError:
    print("PyMuPDF (fitz) is not installed. Install with: pip install PyMuPDF")
    raise SystemExit(1)

from app.services.import_service import ImportService
from app.repositories.question_repo import QuestionRepository
from app.database import SessionLocal, Base, engine

# ensure tables exist
Base.metadata.create_all(bind=engine)

PDF_NAME = "M1 Balance Sheet, Income Statement, and Comprehensive Income - Answers.pdf"
UPLOADS_DIR = Path(__file__).parent.parent / "uploads"
PDF_PATH = UPLOADS_DIR / PDF_NAME

if not PDF_PATH.exists():
    print(f"PDF not found at {PDF_PATH}")
    raise SystemExit(1)

content = PDF_PATH.read_bytes()
svc = ImportService(uploads_dir=str(UPLOADS_DIR))
print(f"Importing {PDF_PATH}...")
res = svc.import_pdf_bytes(PDF_NAME, content, topic_code="F1")
print(f"Parsed {len(res.get('items', []))} items")

# persist into quiz.db
session = SessionLocal()
repo = QuestionRepository(session)
count = 0
for item in res.get('items', []):
    try:
        q = repo.create_question(item)
        count += 1
    except Exception as e:
        session.rollback()
        print('Error saving item:', e)

print(f"Saved {count} items to database")

# print sample questions (most recent 5)
from app.models.models import Question
qs = session.query(Question).order_by(Question.id.desc()).limit(5).all()
for q in qs:
    print('---')
    print(f"id={q.id} status={q.parse_status} page={q.pdf_page}")
    print(q.question_text[:200].replace('\n',' '))
    for o in q.options:
        print(f"  {o.option_label}. {o.option_text}")

session.close()
print('Done')
