import pytest
from app.services.question_extractor import QuestionExtractor
from app.services.option_extractor import OptionExtractor
from app.services.explanation_extractor import ExplanationExtractor

SAMPLE_TEXT = """
QUESTION 1
A company reports the following information. Which is correct?
A. The net income is $100.
B) The net income is $200.
C. The net income is $300.
D. The net income is $400.

Explanation
Choice "B" is correct because of X.

QUESTION 2
Another question text that spans
multiple lines and even a page break.
A) Option A text spans lines and includes values.
B. Option B text.
C) Option C text.
D) Option D text.

Explanation
Choice 'C' is correct.
"""

def test_question_extraction():
    qe = QuestionExtractor(SAMPLE_TEXT)
    qlist = qe.extract_questions()
    assert len(qlist) >= 2
    q1_text, q1_opts = qlist[0]
    assert "Which is correct" in q1_text
    assert q1_opts.strip().startswith("A")

def test_option_extraction():
    qe = QuestionExtractor(SAMPLE_TEXT)
    qlist = qe.extract_questions()
    _, optblock = qlist[0]
    oe = OptionExtractor(optblock)
    opts = oe.extract_options()
    labels = [o['option_label'] for o in opts]
    assert labels == ['A', 'B', 'C', 'D']
    assert opts[-1]['option_text'] == 'The net income is $400.'
    assert all('Explanation' not in option['option_text'] for option in opts)

def test_explanation_extractor():
    ee = ExplanationExtractor(SAMPLE_TEXT)
    # extract explanation for first question by giving following_text as full text
    qlist = QuestionExtractor(SAMPLE_TEXT).extract_questions()
    qtext, optblock = qlist[0]
    explanation = ee.extract_explanation(qtext, SAMPLE_TEXT)
    assert "Choice \"B\" is correct" in explanation or "Choice 'B' is correct" in explanation
