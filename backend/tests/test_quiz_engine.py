from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.repositories.question_repo import QuestionRepository
from app.services.quiz_service import QuizService


def create_test_db():
    engine = create_engine('sqlite:///:memory:', connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)
    return SessionLocal()


def make_question_payload(i, topic='F1'):
    return {
        'topic_code': topic,
        'topic_name': 'Test Topic',
        'question_text': f'Question {i} text',
        'correct_option': 'A',
        'explanation': 'Because',
        'source_pdf': 'test.pdf',
        'pdf_page': None,
        'options': [
            {'option_label': 'A', 'option_text': 'Opt A'},
            {'option_label': 'B', 'option_text': 'Opt B'},
            {'option_label': 'C', 'option_text': 'Opt C'},
            {'option_label': 'D', 'option_text': 'Opt D'},
        ],
    }


def test_topic_quiz_no_repeat():
    db = create_test_db()
    repo = QuestionRepository(db)
    # create 5 approved questions in F1
    for i in range(5):
        p = make_question_payload(i, topic='F1')
        p['parse_status'] = 'approved'
        repo.create_question(p)

    svc = QuizService(db)
    res1 = svc.generate_topic_quiz('F1', 3)
    assert 'questions' in res1 and len(res1['questions']) == 3
    first_ids = {item['id'] for item in res1['questions']}
    for question_id in first_ids:
        repo.upsert_question_stat(question_id, seen_inc=1)

    res2 = svc.generate_topic_quiz('F1', 2)
    # after first 3 are submitted/consumed, the remaining 2 are returned
    assert 'questions' in res2 and len(res2['questions']) == 2
    assert first_ids.isdisjoint({item['id'] for item in res2['questions']})
    for item in res2['questions']:
        repo.upsert_question_stat(item['id'], seen_inc=1)

    # All five questions now have one attempt, so selection restarts at random.
    res3 = svc.generate_topic_quiz('F1', 1)
    assert 'questions' in res3 and len(res3['questions']) == 1
    assert res3['exhausted'] is True


def test_random_quiz_no_repeat_across_topics():
    db = create_test_db()
    repo = QuestionRepository(db)
    # create 6 questions across topics
    for i in range(6):
        topic = 'F' + str((i % 3) + 1)
        p = make_question_payload(i, topic=topic)
        p['parse_status'] = 'approved'
        repo.create_question(p)

    svc = QuizService(db)
    res = svc.generate_random_quiz(4)
    assert 'questions' in res and len(res['questions']) == 4
    for item in res['questions']:
        repo.upsert_question_stat(item['id'], seen_inc=1)
    # after consuming those questions, two never-attempted questions remain
    assert repo.count_unattempted() == 2


def test_question_search_prefers_word_matches_then_uses_similarity():
    db = create_test_db()
    repo = QuestionRepository(db)

    first = make_question_payload(1)
    first["question_text"] = "What is the accounting treatment for inventory?"
    first["parse_status"] = "approved"
    repo.create_question(first)

    second = make_question_payload(2)
    second["question_text"] = "How is cash flow presented in financial statements?"
    second["parse_status"] = "approved"
    repo.create_question(second)

    exact_items, exact_match = repo.search_questions("accounting inventory")
    assert exact_match == "exact"
    assert len(exact_items) == 1
    assert exact_items[0]["question_text"].startswith("What is the accounting")

    similar_items, similar_match = repo.search_questions("acounting")
    assert similar_match == "similarity"
    assert similar_items
    assert similar_items[0]["question_text"].startswith("What is the accounting")


def test_question_list_paginates_by_category():
    db = create_test_db()
    repo = QuestionRepository(db)
    for i in range(3):
        payload = make_question_payload(i)
        payload["parse_status"] = "approved"
        repo.create_question(payload)

    first_page, total = repo.list_questions_by_category_page("all", page=1, per_page=2)
    second_page, _ = repo.list_questions_by_category_page("all", page=2, per_page=2)

    assert total == 3
    assert len(first_page) == 2
    assert len(second_page) == 1
    assert first_page[0]["id"] != second_page[0]["id"]
