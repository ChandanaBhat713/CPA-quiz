try:
    import pymupdf as fitz
except ImportError:  # PyMuPDF < 2.0
    import fitz  # type: ignore

class PDFParser:
    def __init__(self, file_path: str):
        self.doc = fitz.open(file_path)
        self.file_path = file_path

    def num_pages(self) -> int:
        return self.doc.page_count

    def get_page_text(self, page_no: int) -> str:
        page = self.doc.load_page(page_no)
        return page.get_text("text")

    def get_page_blocks(self, page_no: int):
        page = self.doc.load_page(page_no)
        return page.get_text("blocks")

    def get_drawings(self, page_no: int):
        page = self.doc.load_page(page_no)
        return page.get_drawings()

    def close(self):
        self.doc.close()

    def get_page_words(self, page_no: int):
        """Return list of words with their bbox for the page.

        Each item: (x0, y0, x1, y1, "word", block_no, line_no, word_no)
        """
        page = self.doc.load_page(page_no)
        return page.get_text("words")

    def get_page_textdict(self, page_no: int):
        """Return text as dict (blocks/spans) for advanced processing."""
        page = self.doc.load_page(page_no)
        return page.get_text("dict")
