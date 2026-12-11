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
    source_hash = Column(String(64), index=True)
    pdf_page = Column(Integer)
    parse_status = Column(String, default="pending")
    seen = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())

    options = relationship("Option", back_populates="question", cascade="all, delete-orphan", passive_deletes=True)
    bookmarks = relationship("Bookmark", back_populates="question", cascade="all, delete-orphan", passive_deletes=True)
    stats = relationship("QuestionStat", back_populates="question", uselist=False, cascade="all, delete-orphan", passive_deletes=True)

class Option(Base):
    __tablename__ = "options"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    option_label = Column(String, nullable=False)
    option_text = Column(Text, nullable=False)
    display_order = Column(Integer)

    question = relationship("Question", back_populates="options")

class Bookmark(Base):
    __tablename__ = "bookmarks"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), unique=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    question = relationship("Question", back_populates="bookmarks")

class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    score = Column(Integer)
    total_questions = Column(Integer)
    percentage = Column(Integer)
    duration_seconds = Column(Integer)
    submission_id = Column(String, unique=True, index=True, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    payloads = relationship("QuizAttemptPayload", back_populates="attempt", cascade="all, delete-orphan", passive_deletes=True)


class QuizAttemptPayload(Base):
    __tablename__ = "quiz_attempt_payloads"

    id = Column(Integer, primary_key=True, index=True)
    attempt_id = Column(Integer, ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False)
    payload = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

    attempt = relationship("QuizAttempt", back_populates="payloads")

class QuestionStat(Base):
    __tablename__ = "question_stats"

    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True)
    times_seen = Column(Integer, default=0)
    times_correct = Column(Integer, default=0)
    times_incorrect = Column(Integer, default=0)

    question = relationship("Question", back_populates="stats")
