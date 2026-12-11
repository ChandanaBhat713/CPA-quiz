import re
from typing import Dict, List

OPTION_BLOCK_RE = re.compile(r"\n?\s*([A-D])\s*[\.|\)]\s*(.*?)(?=(\n\s*[A-D]\s*[\.|\)])|\Z)", re.S)
EXPLANATION_HEADER_RE = re.compile(r"(?im)^\s*Explanation\s*:?\s*(?:\r?\n|$)")

class OptionExtractor:
    def __init__(self, block: str):
        self.block = block

    def extract_options(self) -> List[Dict[str, str]]:
        opts = []
        # The PDF text often places the explanation immediately after the
        # options. Without this boundary, the final option captures the
        # entire explanation because there is no following A-D label.
        explanation_header = EXPLANATION_HEADER_RE.search(self.block)
        option_block = self.block[:explanation_header.start()] if explanation_header else self.block

        for m in OPTION_BLOCK_RE.finditer(option_block):
            label = m.group(1)
            text = m.group(2).strip()
            opts.append({"option_label": label, "option_text": text})
        return opts
