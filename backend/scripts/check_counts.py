import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.database import SessionLocal
from app.models.models import Question

def main():
    s = SessionLocal()
    try:
        total = s.query(Question).count()
        approved = s.query(Question).filter(Question.parse_status=='approved').count()
        approved_unseen = s.query(Question).filter(Question.parse_status=='approved', Question.seen==0).count()
        print(f"total={total}")
        print(f"approved={approved}")
        print(f"approved_unseen={approved_unseen}")
    finally:
        s.close()

if __name__ == '__main__':
    main()
