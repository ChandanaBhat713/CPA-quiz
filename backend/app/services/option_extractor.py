import re
from typing import Dict, List

OPTION_BLOCK_RE = re.compile(r"\n?\s*([A-D])\s*[\.|\)]\s*(.*?)(?=(\n\s*[A-D]\s*[\.|\)])|\Z)", re.S)

class OptionExtractor:
    def __init__(self, block: str):
        self.block = block

    def extract_options(self) -> List[Dict[str, str]]:
        opts = []
        for m in OPTION_BLOCK_RE.finditer(self.block):
            label = m.group(1)
            text = m.group(2).strip()
            opts.append({"option_label": label, "option_text": text})
        return opts
