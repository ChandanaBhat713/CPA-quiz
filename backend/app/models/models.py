from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    topic_code = Column(String, nullable=False)
    topic_name = Column(String, nullable=False)
    question_text = Column(Text, nullable=False)
    correct_option = Column(String, nullable=False)
    explanation = Column(Text)
    source_pdf = Column(String)
    pdf_page = Column(Integer)
    parse_status = Column(String, default="pending")
    seen = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())

    options = relationship("Option", back_populates="question", cascade="all, delete-orphan")

class Option(Base):
    __tablename__ = "options"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    option_label = Column(String, nullable=False)
    option_text = Column(Text, nullable=False)
    display_order = Column(Integer)

    question = relationship("Question", back_populates="options")

class Bookmark(Base):
    __tablename__ = "bookmarks"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, unique=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    score = Column(Integer)
    total_questions = Column(Integer)
    percentage = Column(Integer)
    duration_seconds = Column(Integer)
    submission_id = Column(String, unique=True, index=True, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class QuizAttemptPayload(Base):
    __tablename__ = "quiz_attempt_payloads"

    id = Column(Integer, primary_key=True, index=True)
    attempt_id = Column(Integer, ForeignKey("quiz_attempts.id"), nullable=False)
    payload = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

class QuestionStat(Base):
    __tablename__ = "question_stats"

    question_id = Column(Integer, primary_key=True)
    times_seen = Column(Integer, default=0)
    times_correct = Column(Integer, default=0)
    times_incorrect = Column(Integer, default=0)
