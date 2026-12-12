from sqlalchemy import Boolean, Column, Integer, String, Text, ForeignKey, DateTime, UniqueConstraint, func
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
    import_batch_id = Column(Integer, ForeignKey("import_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    parse_error = Column(Text)
    pdf_page = Column(Integer)
    parse_status = Column(String, default="pending")
    seen = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())

    options = relationship("Option", back_populates="question", cascade="all, delete-orphan", passive_deletes=True)
    bookmarks = relationship("Bookmark", back_populates="question", cascade="all, delete-orphan", passive_deletes=True)
    stats = relationship("QuestionStat", back_populates="question", cascade="all, delete-orphan", passive_deletes=True)
    import_batch = relationship("ImportBatch", back_populates="questions")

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
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    created_at = Column(DateTime, server_default=func.now())

    question = relationship("Question", back_populates="bookmarks")
    user = relationship("User", back_populates="bookmarks")

    __table_args__ = (
        UniqueConstraint("user_id", "question_id", name="uq_bookmarks_user_question"),
    )

class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    score = Column(Integer)
    total_questions = Column(Integer)
    percentage = Column(Integer)
    duration_seconds = Column(Integer)
    submission_id = Column(String, unique=True, index=True, nullable=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    created_at = Column(DateTime, server_default=func.now())

    payloads = relationship("QuizAttemptPayload", back_populates="attempt", cascade="all, delete-orphan", passive_deletes=True)
    user = relationship("User", back_populates="attempts")


class QuizAttemptPayload(Base):
    __tablename__ = "quiz_attempt_payloads"

    id = Column(Integer, primary_key=True, index=True)
    attempt_id = Column(Integer, ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False)
    payload = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

    attempt = relationship("QuizAttempt", back_populates="payloads")

class QuestionStat(Base):
    __tablename__ = "question_stats"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    times_seen = Column(Integer, default=0)
    times_correct = Column(Integer, default=0)
    times_incorrect = Column(Integer, default=0)

    question = relationship("Question", back_populates="stats")
    user = relationship("User", back_populates="question_stats")

    __table_args__ = (
        UniqueConstraint("user_id", "question_id", name="uq_question_stats_user_question"),
    )


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=True)
    email_verified = Column(Boolean, nullable=False, default=False, server_default="0")
    password_hash = Column(Text, nullable=False)
    role = Column(String(20), nullable=False, default="student")
    is_active = Column(Boolean, nullable=False, default=True, server_default="1")
    created_at = Column(DateTime, server_default=func.now())

    sessions = relationship("AuthSession", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    bookmarks = relationship("Bookmark", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    attempts = relationship("QuizAttempt", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    question_stats = relationship("QuestionStat", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    password_reset_tokens = relationship("PasswordResetToken", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    email_verification_tokens = relationship("EmailVerificationToken", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)


class ImportBatch(Base):
    __tablename__ = "import_batches"

    id = Column(Integer, primary_key=True, index=True)
    source_hash = Column(String(64), unique=True, index=True, nullable=False)
    filename = Column(String(255), nullable=False)
    topic_code = Column(String(32), nullable=False)
    topic_name = Column(String(255), nullable=False)
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(String(20), nullable=False, default="processing")
    total_questions = Column(Integer, nullable=False, default=0)
    approved_questions = Column(Integer, nullable=False, default=0)
    invalid_questions = Column(Integer, nullable=False, default=0)
    error_message = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

    uploader = relationship("User")
    questions = relationship("Question", back_populates="import_batch")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="password_reset_tokens")


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="email_verification_tokens")


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="sessions")
