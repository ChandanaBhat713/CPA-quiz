from typing import List, Dict
from app.services.pdf_parser import PDFParser
from app.services.question_extractor import QuestionExtractor
from app.services.option_extractor import OptionExtractor
from app.services.highlight_detector import HighlightDetector
from app.services.explanation_extractor import ExplanationExtractor
class ParsePipeline:
    """Orchestrates PDF parsing per-page and attempts to detect correct options via highlights.

    Note: This initial implementation parses on a per-page basis (questions spanning pages
    may be split). The pipeline is designed to be extended for multi-page merging.
    """

    def __init__(self, file_path: str):
        self.parser = PDFParser(file_path)

    def close(self):
        self.parser.close()

    def parse(self, topic_code: str, topic_name: str | None = None) -> List[Dict]:
        items = []
        # Build full text to allow multi-page question detection
        pages = [self.parser.get_page_text(i) for i in range(self.parser.num_pages())]
        full_text = "\n".join(pages)

        qe = QuestionExtractor(full_text)
        qlist = qe.extract_questions()

        # create cumulative lengths to map char-offset to page number
        cum_lengths = []
        total = 0
        for p in pages:
            total += len(p) + 1
            cum_lengths.append(total)

        for qtext, optblock in qlist:
            # find position of qtext in full_text to infer page
            idx = full_text.find(qtext)
            page_no = 0
            if idx >= 0:
                for i, cl in enumerate(cum_lengths):
                    if idx < cl:
                        page_no = i
                        break
            # following text after the question to help explanation extraction
            following_text = ""
            if idx >= 0:
                following_text = full_text[idx + len(qtext):]
            else:
                following_text = full_text

            oe = OptionExtractor(optblock)
            options = oe.extract_options()
            option_labels = [o["option_label"] for o in options]

            correct = ""
            # attempt highlight-based detection on inferred page and neighbors
            if option_labels:
                # check inferred page then neighbors
                for pcheck in (page_no, max(0, page_no - 1), min(self.parser.num_pages() - 1, page_no + 1)):
                    try:
                        found = HighlightDetector.detect_correct_option_for_page(self.parser, pcheck, option_labels)
                        if found:
                            correct = found
                            break
                    except Exception:
                        continue

            # attempt explanation from surrounding text
            ee = ExplanationExtractor(full_text)
            explanation = ee.extract_explanation(qtext, following_text)

            obj = {
                "topic_code": topic_code,
                "topic_name": topic_name or topic_code,
                "question_text": qtext.strip(),
                "correct_option": correct or "",
                "explanation": explanation,
                "source_pdf": self.parser.file_path,
                "pdf_page": page_no + 1 if page_no is not None else None,
                "options": options,
            }
            items.append(obj)

        return items
