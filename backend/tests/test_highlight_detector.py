from app.services.highlight_detector import HighlightDetector

class DummyParser:
    def __init__(self, words, drawings, textdict=None):
        self._words = words
        self._drawings = drawings
        self._textdict = textdict or {"blocks": []}

    def get_drawings(self, page_no):
        return self._drawings

    def get_page_words(self, page_no):
        return self._words

    def get_page_textdict(self, page_no):
        return self._textdict


def test_detect_correct_option_for_page():
    # words: each tuple (x0,y0,x1,y1, word)
    words = [
        (10, 10, 20, 20, 'A.'),
        (30, 10, 200, 40, 'Option A text'),
        (10, 50, 20, 60, 'B.'),
        (30, 50, 200, 80, 'Option B text'),
    ]
    # drawing: a blue highlight overlapping label A bbox
    # We'll provide bbox that intersects A label bbox
    drawings = [
        {'fill': (0.0, 0.0, 0.8), 'bbox': (5, 5, 25, 25)},
    ]
    parser = DummyParser(words, drawings)
    found = HighlightDetector.detect_correct_option_for_page(parser, 0, ['A', 'B'])
    assert found == 'A'
 