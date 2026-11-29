from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.repositories.question_repo import QuestionRepository


def create_test_db():
    engine = create_engine('sqlite:///:memory:', connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)
    return SessionLocal()


def make_question_payload(i, source='import1.pdf'):
    return {
        'topic_code': 'F1',
        'topic_name': 'Test Topic',
        'question_text': f'Question {i} text',
        'correct_option': 'A',
        'explanation': 'Because',
        'source_pdf': source,
        'pdf_page': None,
        'options': [
            {'option_label': 'A', 'option_text': 'Opt A'},
            {'option_label': 'B', 'option_text': 'Opt B'},
        ],
    }


def test_list_and_get_imports_and_approve():
    db = create_test_db()
    repo = QuestionRepository(db)

    # insert pending questions for two sources
    for i in range(3):
        p = make_question_payload(i, source='import1.pdf')
        p['parse_status'] = 'pending'
        repo.create_question(p)
    for i in range(2):
        p = make_question_payload(i + 10, source='import2.pdf')
        p['parse_status'] = 'pending'
        repo.create_question(p)

    groups = repo.list_pending_imports()
    # should report two sources
    assert any(g['source_pdf'] == 'import1.pdf' and g['count'] == 3 for g in groups)
    assert any(g['source_pdf'] == 'import2.pdf' and g['count'] == 2 for g in groups)

    items = repo.get_questions_by_source('import1.pdf')
    assert len(items) == 3

    # approve a single question
    qid = items[0].id
    ok = repo.approve_question(qid)
    assert ok is True
    q = repo.get_question(qid)
    assert q.parse_status == 'approved'

    # approve by source
    count = repo.approve_by_source('import2.pdf')
    assert count == 2


def test_update_question_updates_options():
    db = create_test_db()
    repo = QuestionRepository(db)

    p = make_question_payload(1, source='import3.pdf')
    p['parse_status'] = 'pending'
    q = repo.create_question(p)

    # update question_text and options
    payload = {
        'question_text': 'Updated text',
        'options': [
            {'option_label': 'A', 'option_text': 'New A'},
            {'option_label': 'B', 'option_text': 'New B'},
            {'option_label': 'C', 'option_text': 'New C'},
        ]
    }
    updated = repo.update_question(q.id, payload)
    assert updated.question_text == 'Updated text'
    assert len(updated.options) == 3
    labels = {o.option_label for o in updated.options}
    assert labels == {'A', 'B', 'C'}
    # end of test