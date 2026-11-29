from typing import List, Tuple, Any


def _is_blue_color(color: Tuple[float, ...]) -> bool:
    if not color or len(color) < 3:
        return False
    r, g, b = color[:3]
    # normalize 0-255 -> 0-1 if needed
    try:
        if r > 1 or g > 1 or b > 1:
            r, g, b = r / 255.0, g / 255.0, b / 255.0
    except Exception:
        pass
    # heuristics: blue has a higher blue channel and moderate/low red/green
    return (b > 0.45) and (r < 0.5) and (g < 0.6)


class HighlightDetector:
    """Detect blue highlight rectangles and match them to option labels on a page.

    Methods operate on a `PDFParser` instance to access page drawings and word positions.
    """

    @staticmethod
    def detect_highlight_bboxes(drawings: List[dict]) -> List[Tuple[float, float, float, float]]:
        bboxes = []
        for d in drawings:
            try:
                color = None
                if d.get("fill"):
                    color = d.get("fill")
                elif d.get("color"):
                    color = d.get("color")
                if color and _is_blue_color(tuple(color)):
                    # PyMuPDF returns bbox as a Rect-like sequence
                    bbox = d.get("bbox") or d.get("rect")
                    if bbox:
                        bboxes.append(tuple(bbox))
            except Exception:
                continue
        return bboxes

    @staticmethod
    def _rects_intersect(a, b) -> bool:
        ax0, ay0, ax1, ay1 = a
        bx0, by0, bx1, by1 = b
        return not (ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0)

    @staticmethod
    def detect_correct_option_for_page(parser: Any, page_no: int, option_labels: List[str]) -> str:
        """Return option label (A/B/C/D) if a highlight intersects it on the page, else ''."""
        drawings = parser.get_drawings(page_no)
        highlights = HighlightDetector.detect_highlight_bboxes(drawings)
        if not highlights:
            return ""

        words = parser.get_page_words(page_no)
        # build mapping of option label -> bbox (aggregate of nearby words)
        label_bboxes = {}
        normalized_labels = {lab.upper(): lab.upper() for lab in option_labels}

        # prepare token variants for quick membership checks
        variants = set()
        for l in normalized_labels:
            variants.add(l)
            variants.add(f"{l}.")
            variants.add(f"{l})")

        for w in words:
            # words can be (x0,y0,x1,y1, word, ...) or similar
            if len(w) >= 5:
                x0, y0, x1, y1, word = w[0], w[1], w[2], w[3], w[4]
            else:
                continue
            token = str(word).strip().upper().rstrip()
            # token like 'A.' or 'A)'
            if token in variants:
                lab = token[0]
                if lab in normalized_labels:
                    if lab not in label_bboxes:
                        label_bboxes[lab] = [x0, y0, x1, y1]
                    else:
                        bx0, by0, bx1, by1 = label_bboxes[lab]
                        label_bboxes[lab] = [min(bx0, x0), min(by0, y0), max(bx1, x1), max(by1, y1)]

        # fallback: if no label bboxes found, try to group by lines starting with labels in text dict
        if not label_bboxes:
            td = parser.get_page_textdict(page_no)
            for block in td.get("blocks", []):
                for line in block.get("lines", []):
                    if not line.get("spans"):
                        continue
                    first_span_text = line["spans"][0].get("text", "").strip()
                    if first_span_text and first_span_text[0].upper() in normalized_labels:
                        lab = first_span_text[0].upper()
                        bbox = line.get("bbox")
                        if bbox:
                            label_bboxes[lab] = list(bbox)

        # check overlap between highlights and label bboxes
        for hl in highlights:
            for lab, lb in label_bboxes.items():
                if HighlightDetector._rects_intersect(hl, lb):
                    return lab

        # no match
        return ""
