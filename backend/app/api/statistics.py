from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.repositories.question_repo import QuestionRepository
from app.auth import get_current_user
from app.models.models import User

router = APIRouter(prefix="/api", dependencies=[Depends(get_current_user)])

@router.get("/statistics")
def get_statistics(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    repo = QuestionRepository(db)
    return repo.get_statistics(user_id=getattr(current_user, "id", None))
