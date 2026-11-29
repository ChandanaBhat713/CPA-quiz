from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class OptionCreate(BaseModel):
    option_label: str
    option_text: str
    display_order: Optional[int]

class QuestionCreate(BaseModel):
    topic_code: str
    topic_name: str
    question_text: str
    correct_option: str
    explanation: Optional[str] = None
    source_pdf: Optional[str] = None
    pdf_page: Optional[int] = None
    options: List[OptionCreate]

class ImportResult(BaseModel):
    questions_imported: int
    topic: Optional[str] = None
    approved_questions: int = 0
    pending_questions: int = 0

class Topic(BaseModel):
    code: str
    name: str

class ApiResponse(BaseModel):
    detail: str
