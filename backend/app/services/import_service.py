import os
from typing import List, Dict
from app.services.pipeline import ParsePipeline
from app.services.topic_catalog import TOPICS, topic_name_for_code

class ImportService:
    def __init__(self, uploads_dir: str = "uploads"):
        self.uploads_dir = uploads_dir

    def _save_upload(self, file) -> str:
        os.makedirs(self.uploads_dir, exist_ok=True)
        dst = os.path.join(self.uploads_dir, file.filename)
        with open(dst, "wb") as f:
            f.write(file.file.read())
        return dst

    def import_pdf_bytes(self, filename: str, content: bytes, topic_code: str) -> Dict:
        """Save raw bytes to uploads and run the parse pipeline."""
        os.makedirs(self.uploads_dir, exist_ok=True)
        dst = os.path.join(self.uploads_dir, filename)
        with open(dst, "wb") as f:
            f.write(content)
        pipeline = ParsePipeline(dst)
        try:
            items = pipeline.parse(topic_code, topic_name_for_code(topic_code))
        finally:
            pipeline.close()

        from app.services.import_validator import ImportValidator

        validated = ImportValidator.validate_items(items)

        return {"questions_imported": len(validated), "topic": TOPICS.get(topic_code, topic_code), "items": validated}

    def import_pdf(self, file, topic_code: str) -> Dict:
        path = self._save_upload(file)
        pipeline = ParsePipeline(path)
        try:
            items = pipeline.parse(topic_code, topic_name_for_code(topic_code))
        finally:
            pipeline.close()

        # validate items
        from app.services.import_validator import ImportValidator

        validated = ImportValidator.validate_items(items)

        return {"questions_imported": len(validated), "topic": TOPICS.get(topic_code, topic_code), "items": validated}
