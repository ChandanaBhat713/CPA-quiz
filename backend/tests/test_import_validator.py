from app.services.import_validator import ImportValidator


def test_validate_item_minimum():
    item = {
        'question_text': 'What is 2+2?',
        'options': [
            {'option_label': 'A', 'option_text': '3'},
            {'option_label': 'B', 'option_text': '4'},
        ],
        'correct_option': 'B'
    }
    v = ImportValidator.validate_item(item)
    assert v['parse_status'] == 'pending'
    assert v['correct_option'] == 'B'


def test_validate_item_invalid():
    item = {'question_text': '', 'options': [{'option_label': 'A', 'option_text': 'Only one'}]}
    v = ImportValidator.validate_item(item)
    assert v['parse_status'] == 'invalid'
        # Removed stray patch marker