import re
from difflib import SequenceMatcher
from sqlalchemy.orm import Session
from app.models.models import Question, Option
from typing import List
from sqlalchemy import and_, func, or_
from typing import Dict, Any
from app.models.models import QuizAttempt, QuestionStat, Bookmark
from sqlalchemy import select
from typing import Tuple
from app.services.topic_catalog import topic_name_for_code

QUESTION_CATEGORIES = {
    "all",
    "attempted",
    "unattempted",
    "incorrect",
    "unattempted_or_incorrect",
}


def normalize_question_category(category: str | None) -> str:
    return category if category in QUESTION_CATEGORIES else "all"

class QuestionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_question(self, qdata: dict) -> Question:
        options = qdata.pop("options", [])
        q = Question(**qdata)
        self.db.add(q)
        self.db.flush()  # assign id
        for i, opt in enumerate(options):
            o = Option(
                question_id=q.id,
                option_label=opt.get("option_label"),
                option_text=opt.get("option_text"),
                display_order=opt.get("display_order", i),
            )
            self.db.add(o)
        self.db.commit()
        self.db.refresh(q)
        return q

    def list_unseen_by_topic(self, topic_code: str, limit: int, user_id: int | None = None):
        return (
            self.db.query(Question)
            .outerjoin(QuestionStat, self._stats_join(user_id))
            .filter(
                Question.topic_code == topic_code,
                Question.parse_status == "approved",
                func.coalesce(QuestionStat.times_seen, 0) == 0,
            )
            .order_by(func.random())
            .limit(limit)
            .all()
        )

    @staticmethod
    def _stats_join(user_id: int | None):
        return and_(Question.id == QuestionStat.question_id, QuestionStat.user_id == user_id)

    def list_questions_by_category(self, category: str = "all", user_id: int | None = None) -> List[Dict[str, Any]]:
        items, _ = self.list_questions_by_category_page(category, page=1, per_page=1_000_000, user_id=user_id)
        return items

    def list_questions_by_category_page(
        self,
        category: str = "all",
        page: int = 1,
        per_page: int = 20,
        user_id: int | None = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        query = (
            self.db.query(Question, QuestionStat)
            .outerjoin(QuestionStat, self._stats_join(user_id))
            .filter(Question.parse_status == "approved")
        )
        filtered = self._filter_question_category(query, category)
        total = filtered.count()
        page, per_page = self._normalize_pagination(page, per_page)
        page = min(page, max(1, (total + per_page - 1) // per_page))
        rows = (
            filtered.order_by(Question.id.asc())
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return self._question_items(rows), total

    def search_questions(self, search: str, category: str = "all", user_id: int | None = None) -> Tuple[List[Dict[str, Any]], str]:
        items, _, match_type = self.search_questions_page(
            search,
            category,
            page=1,
            per_page=1_000_000,
            user_id=user_id,
        )
        return items, match_type

    def search_questions_page(
        self,
        search: str,
        category: str = "all",
        page: int = 1,
        per_page: int = 20,
        user_id: int | None = None,
    ) -> Tuple[List[Dict[str, Any]], int, str]:
        """Search approved questions by words, then fall back to fuzzy matches.

        The first pass requires every search word to occur in the question text.
        If that produces no rows, the same category is ranked with a lightweight
        token similarity score so small spelling mistakes still return useful
        results without adding a new dependency to the backend.
        """
        query_text = (search or "").strip()
        page, per_page = self._normalize_pagination(page, per_page)
        if not query_text:
            items, total = self.list_questions_by_category_page(category, page, per_page, user_id=user_id)
            return items, total, "none"

        terms = re.findall(r"[\w]+", query_text.casefold(), flags=re.UNICODE)
        if not terms:
            return [], 0, "none"

        base_query = (
            self.db.query(Question, QuestionStat)
            .outerjoin(QuestionStat, self._stats_join(user_id))
            .filter(Question.parse_status == "approved")
        )
        exact_query = self._filter_question_category(base_query, category)
        for term in terms:
            exact_query = exact_query.filter(Question.question_text.ilike(f"%{term}%"))

        exact_total = exact_query.count()
        if exact_total:
            page = min(page, max(1, (exact_total + per_page - 1) // per_page))
            exact_rows = (
                exact_query.order_by(Question.id.asc())
                .offset((page - 1) * per_page)
                .limit(per_page)
                .all()
            )
            return self._question_items(exact_rows), exact_total, "exact"

        candidates = self._filter_question_category(base_query, category).all()
        ranked = []
        query_terms = set(terms)
        for question, stat in candidates:
            text_terms = set(re.findall(r"[\w]+", question.question_text.casefold(), flags=re.UNICODE))
            if not text_terms:
                continue
            term_scores = [
                max(SequenceMatcher(None, term, candidate).ratio() for candidate in text_terms)
                for term in query_terms
            ]
            average_score = sum(term_scores) / len(term_scores)
            phrase_score = SequenceMatcher(
                None,
                " ".join(sorted(query_terms)),
                " ".join(sorted(text_terms)),
            ).ratio()
            score = (average_score * 0.85) + (phrase_score * 0.15)
            ranked.append((score, question.id, question, stat))

        ranked.sort(key=lambda item: (-item[0], item[1]))
        total = len(ranked)
        page = min(page, max(1, (total + per_page - 1) // per_page))
        start = (page - 1) * per_page
        similar_rows = [(question, stat) for _, _, question, stat in ranked[start : start + per_page]]
        return self._question_items(similar_rows), total, "similarity" if total else "none"

    @staticmethod
    def _normalize_pagination(page: int, per_page: int) -> Tuple[int, int]:
        return max(1, int(page or 1)), max(1, int(per_page or 20))

    @staticmethod
    def _question_items(rows) -> List[Dict[str, Any]]:
        items = []
        for question, stat in rows:
            attempts = int(stat.times_seen or 0) if stat else 0
            incorrect_attempts = int(stat.times_incorrect or 0) if stat else 0
            status = "Incorrect" if incorrect_attempts else "Attempted" if attempts else "Unattempted"
            items.append(
                {
                    "id": question.id,
                    "question_text": question.question_text,
                    "status": status,
                    "attempts": attempts,
                    "incorrect_attempts": incorrect_attempts,
                }
            )
        return items

    def list_least_attempted_by_topic(self, topic_code: str, limit: int, category: str = "all", user_id: int | None = None):
        """Prefer never-seen questions, then questions with the fewest attempts."""
        query = (
            self.db.query(Question)
            .outerjoin(QuestionStat, self._stats_join(user_id))
            .filter(
                Question.topic_code == topic_code,
                Question.parse_status == "approved",
            )
        )
        query = self._filter_question_category(query, category)
        return query.order_by(
            func.coalesce(QuestionStat.times_seen, 0).asc(),
            func.random(),
        ).limit(limit).all()

    def list_pending_imports(self) -> List[Dict[str, Any]]:
        # Group pending questions by source_pdf
        rows = (
            self.db.query(Question.source_pdf, Question.topic_code, func.count(Question.id).label('count'))
            .filter(Question.parse_status == 'pending')
            .group_by(Question.source_pdf, Question.topic_code)
            .all()
        )
        results = []
        for src, topic_code, cnt in rows:
            results.append({'source_pdf': src, 'topic_code': topic_code, 'count': cnt})
        return results

    def get_questions_by_source(self, source_pdf: str) -> List[Question]:
        return (
            self.db.query(Question)
            .filter(Question.source_pdf == source_pdf, Question.parse_status == 'pending')
            .order_by(Question.id)
            .all()
        )

    def get_question(self, question_id: int) -> Question:
        return self.db.query(Question).filter(Question.id == question_id).one_or_none()

    def update_question(self, question_id: int, data: Dict[str, Any]) -> Question:
        q = self.get_question(question_id)
        if not q:
            return None
        # update top-level question fields
        options_payload = None
        for k, v in data.items():
            if k == 'options':
                options_payload = v
                continue
            if hasattr(q, k):
                setattr(q, k, v)

        # if options provided, replace existing options with new set
        if options_payload is not None:
            # remove existing options via bulk delete to avoid session state issues
            self.db.query(Option).filter(Option.question_id == q.id).delete(synchronize_session=False)
            self.db.flush()
            for i, opt in enumerate(options_payload):
                o = Option(
                    question_id=q.id,
                    option_label=opt.get('option_label'),
                    option_text=opt.get('option_text'),
                    display_order=opt.get('display_order', i),
                )
                self.db.add(o)

        self.db.add(q)
        self.db.commit()
        self.db.refresh(q)
        return q

    def delete_question(self, question_id: int) -> bool:
        q = self.get_question(question_id)
        if not q:
            return False
        # These tables do not have ORM relationships with Question, so remove
        # their rows explicitly before deleting the question itself.
        self.db.query(Bookmark).filter(Bookmark.question_id == question_id).delete(synchronize_session=False)
        self.db.query(QuestionStat).filter(QuestionStat.question_id == question_id).delete(synchronize_session=False)
        self.db.delete(q)
        self.db.commit()
        return True

    def reset_history(self, user_id: int | None = None) -> int:
        query = self.db.query(QuestionStat)
        if user_id is None:
            res = query.delete(synchronize_session=False)
        else:
            res = query.filter(QuestionStat.user_id == user_id).delete(synchronize_session=False)
        self.db.commit()
        return res

    def approve_question(self, question_id: int) -> bool:
        q = self.get_question(question_id)
        if not q:
            return False
        q.parse_status = 'approved'
        # mark as unseen so it becomes available for topic quizzes
        q.seen = 0
        self.db.add(q)
        self.db.commit()
        return True

    def approve_by_source(self, source_pdf: str) -> int:
        # approve all pending questions for this source and mark them unseen
        # `source_pdf` may be a single string or an iterable of candidate strings
        if isinstance(source_pdf, (list, tuple, set)):
            res = (
                self.db.query(Question)
                .filter(Question.source_pdf.in_(list(source_pdf)), Question.parse_status == 'pending')
                .update({Question.parse_status: 'approved', Question.seen: 0}, synchronize_session=False)
            )
        else:
            res = (
                self.db.query(Question)
                .filter(Question.source_pdf == source_pdf, Question.parse_status == 'pending')
                .update({Question.parse_status: 'approved', Question.seen: 0}, synchronize_session=False)
            )
        self.db.commit()
        return res

    def get_random_unseen(self, limit: int, category: str = "all", user_id: int | None = None):
        query = (
            self.db.query(Question)
            .outerjoin(QuestionStat, self._stats_join(user_id))
            .filter(Question.parse_status == 'approved')
        )
        query = self._filter_question_category(query, category)
        return query.order_by(func.coalesce(QuestionStat.times_seen, 0).asc(), func.random()).limit(limit).all()

    @staticmethod
    def _filter_question_category(query, category: str):
        category = normalize_question_category(category)
        attempts = func.coalesce(QuestionStat.times_seen, 0)
        incorrect = func.coalesce(QuestionStat.times_incorrect, 0)
        if category == "attempted":
            return query.filter(attempts > 0)
        if category == "unattempted":
            return query.filter(attempts == 0)
        if category == "incorrect":
            return query.filter(incorrect > 0)
        if category == "unattempted_or_incorrect":
            return query.filter(or_(attempts == 0, incorrect > 0))
        return query

    def count_questions_by_category(self, category: str = "all", topic_code: str = None, user_id: int | None = None) -> int:
        query = (
            self.db.query(Question.id)
            .outerjoin(QuestionStat, self._stats_join(user_id))
            .filter(Question.parse_status == "approved")
        )
        if topic_code:
            query = query.filter(Question.topic_code == topic_code)
        return self._filter_question_category(query, category).count()

    def count_unattempted(self, topic_code: str = None, user_id: int | None = None) -> int:
        return self.count_questions_by_category("unattempted", topic_code, user_id=user_id)

    def mark_questions_seen(self, ids: list, user_id: int | None = None):
        if not ids:
            return 0
        if user_id is not None:
            return 0
        res = self.db.query(Question).filter(Question.id.in_(ids)).update({Question.seen: 1}, synchronize_session=False)
        self.db.commit()
        return res

    def create_quiz_attempt(
        self,
        score: int,
        total_questions: int,
        percentage: float,
        duration_seconds: int,
        submission_id: str = None,
        user_id: int | None = None,
    ) -> QuizAttempt:
        qa = QuizAttempt(
            score=score,
            total_questions=total_questions,
            percentage=percentage,
            duration_seconds=duration_seconds,
            submission_id=submission_id,
            user_id=user_id,
        )
        self.db.add(qa)
        self.db.commit()
        self.db.refresh(qa)
        return qa

    def get_quiz_attempt_by_submission_id(self, submission_id: str, user_id: int | None = None) -> QuizAttempt:
        if not submission_id:
            return None
        return (
            self.db.query(QuizAttempt)
            .filter(QuizAttempt.submission_id == submission_id, QuizAttempt.user_id == user_id)
            .one_or_none()
        )

    def save_attempt_payload(self, attempt_id: int, payload: str) -> None:
        from app.models.models import QuizAttemptPayload

        p = QuizAttemptPayload(attempt_id=attempt_id, payload=payload)
        self.db.add(p)
        self.db.commit()

    def get_quiz_attempt(self, attempt_id: int, user_id: int | None = None) -> QuizAttempt:
        return self.db.query(QuizAttempt).filter(QuizAttempt.id == attempt_id, QuizAttempt.user_id == user_id).one_or_none()

    def get_question_stats(self, question_id: int, user_id: int | None = None) -> QuestionStat:
        return (
            self.db.query(QuestionStat)
            .filter(QuestionStat.question_id == question_id, QuestionStat.user_id == user_id)
            .one_or_none()
        )

    def upsert_question_stat(self, question_id: int, seen_inc: int = 0, correct_inc: int = 0, incorrect_inc: int = 0, user_id: int | None = None):
        qs = self.get_question_stats(question_id, user_id=user_id)
        if not qs:
            qs = QuestionStat(question_id=question_id, user_id=user_id, times_seen=seen_inc, times_correct=correct_inc, times_incorrect=incorrect_inc)
            self.db.add(qs)
        else:
            qs.times_seen = (qs.times_seen or 0) + seen_inc
            qs.times_correct = (qs.times_correct or 0) + correct_inc
            qs.times_incorrect = (qs.times_incorrect or 0) + incorrect_inc
            self.db.add(qs)
        self.db.commit()
        return qs

    # Bookmark operations
    def create_bookmark(self, question_id: int, user_id: int | None = None) -> Bookmark:
        existing = (
            self.db.query(Bookmark)
            .filter(Bookmark.question_id == question_id, Bookmark.user_id == user_id)
            .one_or_none()
        )
        if existing:
            return existing
        b = Bookmark(question_id=question_id, user_id=user_id)
        self.db.add(b)
        self.db.commit()
        self.db.refresh(b)
        return b

    def list_bookmarks(self, user_id: int | None = None) -> List[Bookmark]:
        return (
            self.db.query(Bookmark)
            .filter(Bookmark.user_id == user_id)
            .order_by(Bookmark.created_at.desc())
            .all()
        )

    def list_bookmarks_paginated(self, page: int = 1, per_page: int = 20, q: str = None, user_id: int | None = None) -> Tuple[List[Bookmark], int]:
        """Return (bookmarks, total_count). Optionally filter by question text using `q`."""
        query = self.db.query(Bookmark).filter(Bookmark.user_id == user_id).order_by(Bookmark.created_at.desc())
        if q:
            # join with questions to filter by question text
            query = query.join(Question, Bookmark.question_id == Question.id).filter(Question.question_text.ilike(f"%{q}%"))

        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()
        return items, total

    def delete_bookmark(self, bookmark_id: int, user_id: int | None = None) -> bool:
        b = (
            self.db.query(Bookmark)
            .filter(Bookmark.id == bookmark_id, Bookmark.user_id == user_id)
            .one_or_none()
        )
        if not b:
            return False
        self.db.delete(b)
        self.db.commit()
        return True

    # Statistics aggregation
    def get_statistics(self, user_id: int | None = None) -> Dict[str, any]:
        total_questions = self.db.query(func.count(Question.id)).scalar()
        approved_questions = self.db.query(func.count(Question.id)).filter(Question.parse_status == 'approved').scalar()
        questions_seen = (
            self.db.query(func.count(QuestionStat.id))
            .join(Question, Question.id == QuestionStat.question_id)
            .filter(
                Question.parse_status == "approved",
                QuestionStat.user_id == user_id,
                QuestionStat.times_seen > 0,
            )
            .scalar()
            or 0
        )
        questions_remaining = max(0, int(approved_questions or 0) - int(questions_seen or 0))
        attempt_query = self.db.query(QuizAttempt).filter(QuizAttempt.user_id == user_id)
        total_attempts = attempt_query.count()
        avg_score = self.db.query(func.avg(QuizAttempt.percentage)).filter(QuizAttempt.user_id == user_id).scalar() or 0
        best_score = self.db.query(func.max(QuizAttempt.percentage)).filter(QuizAttempt.user_id == user_id).scalar() or 0
        worst_score = self.db.query(func.min(QuizAttempt.percentage)).filter(QuizAttempt.user_id == user_id).scalar() or 0

        # overall accuracy from question_stats
        total_seen = self.db.query(func.sum(QuestionStat.times_seen)).filter(QuestionStat.user_id == user_id).scalar() or 0
        total_correct = self.db.query(func.sum(QuestionStat.times_correct)).filter(QuestionStat.user_id == user_id).scalar() or 0
        accuracy = (total_correct / total_seen * 100) if total_seen > 0 else 0

        # topic-wise accuracy
        topic_rows = (
            self.db.query(Question.topic_code, func.sum(QuestionStat.times_correct).label('correct'), func.sum(QuestionStat.times_seen).label('seen'))
            .join(QuestionStat, self._stats_join(user_id), isouter=True)
            .group_by(Question.topic_code)
            .all()
        )
        topic_accuracy = {}
        for row in topic_rows:
            seen = row.seen or 0
            correct = row.correct or 0
            topic_name = topic_name_for_code(row[0])
            topic_accuracy[topic_name] = (correct / seen * 100) if seen > 0 else 0

        status_counts = {
            category: self.count_questions_by_category(category, user_id=user_id)
            for category in (
                "attempted",
                "unattempted",
                "incorrect",
                "unattempted_or_incorrect",
            )
        }

        return {
            'total_questions': int(total_questions or 0),
            'approved_questions': int(approved_questions or 0),
            'questions_seen': int(questions_seen or 0),
            'questions_remaining': int(questions_remaining or 0),
            'total_attempts': int(total_attempts or 0),
            'average_score': float(avg_score),
            'best_score': float(best_score),
            'worst_score': float(worst_score),
            'accuracy_percent': float(accuracy),
            'topic_accuracy': topic_accuracy,
            'status_counts': status_counts,
        }
