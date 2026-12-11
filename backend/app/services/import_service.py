import hashlib
import re
from pathlib import Path
from typing import Dict
from uuid import uuid4
from app.services.pipeline import ParsePipeline
from app.services.topic_catalog import TOPICS, topic_name_for_code

try:
    import pymupdf as fitz
except ImportError:  # PyMuPDF < 2.0
    import fitz  # type: ignore

MAX_PDF_BYTES = 25 * 1024 * 1024
MAX_PDF_PAGES = 500

class ImportService:
    def __init__(self, uploads_dir: str = "uploads"):
        self.uploads_dir = uploads_dir

    def _safe_upload_path(self, filename: str) -> Path:
        upload_dir = Path(self.uploads_dir).resolve()
        upload_dir.mkdir(parents=True, exist_ok=True)
        original_name = re.split(r"[\\/]", str(filename or ""))[-1]
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", original_name).strip("._") or "upload.pdf"
        if not safe_name.lower().endswith(".pdf"):
            safe_name += ".pdf"
        return upload_dir / f"{uuid4().hex}-{safe_name}"

    def _save_content(self, filename: str, content: bytes) -> str:
        if not filename or not filename.lower().endswith(".pdf"):
            raise ValueError("Only PDF uploads are supported")
        if len(content) > MAX_PDF_BYTES:
            raise ValueError(f"PDF files must be {MAX_PDF_BYTES // (1024 * 1024)} MB or smaller")
        if not content.startswith(b"%PDF-"):
            raise ValueError("The uploaded file is not a valid PDF")

        try:
            document = fitz.open(stream=content, filetype="pdf")
            try:
                if document.page_count > MAX_PDF_PAGES:
                    raise ValueError(f"PDF files must contain {MAX_PDF_PAGES} pages or fewer")
            finally:
                document.close()
        except ValueError:
            raise
        except RuntimeError as exc:
            raise ValueError("The uploaded PDF could not be parsed") from exc

        destination = self._safe_upload_path(filename)
        destination.write_bytes(content)
        return str(destination)

    def _save_upload(self, file) -> str:
        content = file.file.read(MAX_PDF_BYTES + 1)
        return self._save_content(file.filename, content)

    def _parse_saved_pdf(self, path: str, topic_code: str) -> list[Dict]:
        pipeline = None
        try:
            pipeline = ParsePipeline(path)
            if pipeline.parser.num_pages() > MAX_PDF_PAGES:
                raise ValueError(f"PDF files must contain {MAX_PDF_PAGES} pages or fewer")
            return pipeline.parse(topic_code, topic_name_for_code(topic_code))
        except Exception:
            try:
                Path(path).unlink(missing_ok=True)
            except OSError:
                pass
            raise
        finally:
            if pipeline is not None:
                pipeline.close()

    def import_pdf_bytes(self, filename: str, content: bytes, topic_code: str) -> Dict:
        """Save raw bytes to uploads and run the parse pipeline."""
        source_hash = hashlib.sha256(content).hexdigest()
        dst = self._save_content(filename, content)
        items = self._parse_saved_pdf(dst, topic_code)

        from app.services.import_validator import ImportValidator

        validated = ImportValidator.validate_items(items)
        for item in validated:
            item["source_hash"] = source_hash

        return {
            "questions_imported": len(validated),
            "topic": TOPICS.get(topic_code, topic_code),
            "source_hash": source_hash,
            "items": validated,
        }

    def import_pdf(self, file, topic_code: str) -> Dict:
        content = file.file.read(MAX_PDF_BYTES + 1)
        return self.import_pdf_bytes(file.filename, content, topic_code)
