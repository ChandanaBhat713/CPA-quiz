from app.database import SessionLocal, Base, engine
from app.models.models import Question

# ensure tables exist
Base.metadata.create_all(bind=engine)

def approve_all():
    session = SessionLocal()
    try:
        res = session.query(Question).filter(Question.parse_status != 'approved').update({Question.parse_status: 'approved'}, synchronize_session=False)
        session.commit()
        print(f"Approved {res} questions")
    finally:
        session.close()

if __name__ == '__main__':
    approve_all()
