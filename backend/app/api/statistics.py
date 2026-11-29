from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.repositories.question_repo import QuestionRepository

router = APIRouter(prefix="/api")

@router.get("/statistics")
def get_statistics(db: Session = Depends(get_db)):
    repo = QuestionRepository(db)
    return repo.get_statistics()
