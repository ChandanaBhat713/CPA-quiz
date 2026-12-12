from typing import Dict

from sqlalchemy.orm import Session

from app.models.models import Question
from app.repositories.question_repo import QuestionRepository, normalize_question_category
from app.services.topic_catalog import topic_name_for_code


class QuizService:
    def __init__(self, db: Session):
        self.repo = QuestionRepository(db)

    @staticmethod
    def _limit(count: int) -> int:
        return max(1, min(int(count or 10), 100))

    def generate_topic_quiz(self, topic_code: str, count: int, category: str = "all", user_id: int | None = None) -> Dict:
        category = normalize_question_category(category)
        questions = self.repo.list_least_attempted_by_topic(
            topic_code,
            limit=self._limit(count),
            category=category,
            user_id=user_id,
        )
        return {
            "questions": [self._question_to_dict(question) for question in questions],
            "count": len(questions),
            "exhausted": self._is_exhausted(category, topic_code, user_id=user_id),
            "category": category,
        }

    def generate_random_quiz(self, count: int, category: str = "all", user_id: int | None = None) -> Dict:
        category = normalize_question_category(category)
        questions = self.repo.get_random_unseen(limit=self._limit(count), category=category, user_id=user_id)
        return {
            "questions": [self._question_to_dict(question) for question in questions],
            "count": len(questions),
            "exhausted": self._is_exhausted(category, user_id=user_id),
            "category": category,
        }

    def _is_exhausted(self, category: str, topic_code: str = None, user_id: int | None = None) -> bool:
        if category == "all":
            return self.repo.count_unattempted(topic_code, user_id=user_id) == 0
        return self.repo.count_questions_by_category(category, topic_code, user_id=user_id) == 0

    def _question_to_dict(self, question: Question) -> Dict:
        return {
            "id": question.id,
            "topic_code": question.topic_code,
            "topic_name": topic_name_for_code(question.topic_code, question.topic_name),
            "question_text": question.question_text,
            "correct_option": question.correct_option,
            "explanation": question.explanation,
            "options": [
                {"id": option.id, "label": option.option_label, "text": option.option_text}
                for option in question.options
            ],
        }
