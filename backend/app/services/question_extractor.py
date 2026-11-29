import re
from typing import List, Tuple

QUESTION_RE = re.compile(r"QUESTION\s*\d+", re.IGNORECASE)
OPTION_RE = re.compile(r"^\s*([A-D])\s*[\.|\)]", re.MULTILINE)

class QuestionExtractor:
    def __init__(self, text: str):
        self.text = text

    def extract_questions(self) -> List[Tuple[str, str]]:
        # Split by QUESTION tokens over the full text to preserve multi-line and page-break questions
        parts = QUESTION_RE.split(self.text)
        results: List[Tuple[str, str]] = []
        # parts[0] is any preamble before first question
        for p in parts[1:]:
            # find where the options begin
            opt_match = OPTION_RE.search(p)
            if opt_match:
                idx = opt_match.start()
                q_text = p[:idx].strip()
                rest = p[idx:].strip()
                results.append((q_text, rest))
            else:
                # If no explicit option labels, try to heuristically split by '\nA.' occurrence
                alt = re.split(r"\n\s*A[\.|\)]", p, maxsplit=1)
                if len(alt) > 1:
                    q_text = alt[0].strip()
                    rest = "A. " + alt[1].strip()
                    results.append((q_text, rest))
                else:
                    # fallback: treat whole part as question without options
                    results.append((p.strip(), ""))
        return results
