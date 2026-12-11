import re

EXPL_RE = re.compile(r"(?im)^\s*Explanation\s*:?\s*(?:\r?\n|$)")
QUESTION_RE = re.compile(r"QUESTION\s*\d+", re.IGNORECASE)

class ExplanationExtractor:
    def __init__(self, text: str):
        self.text = text

    def extract_explanation(self, question_block: str, following_text: str) -> str:
        # Attempt to find 'Explanation' after the question block
        m = EXPL_RE.search(following_text)
        if m:
            start = m.end()
            # take until next QUESTION or end
            nxt = QUESTION_RE.search(following_text, start)
            end = nxt.start() if nxt else len(following_text)
            return following_text[start:end].strip()
        # fallback: try to find Explanation inside block
        m2 = EXPL_RE.search(question_block)
        if m2:
            return question_block[m2.end():].strip()
        return ""
