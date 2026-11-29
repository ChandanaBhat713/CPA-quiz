import sqlite3
import os
path = r"c:\Users\Chandan Bhat\OneDrive\Desktop\Quiz\backend\quiz.db"
print('exists', os.path.exists(path))
conn = sqlite3.connect(path)
cur = conn.cursor()
cur.execute("SELECT name, type FROM sqlite_master WHERE type IN ('table','view')")
print('tables', cur.fetchall())
for tbl in ['questions', 'quiz_attempts', 'quiz_attempt_payload', 'question_stats']:
    try:
        cur.execute(f'PRAGMA table_info({tbl})')
        print(tbl, cur.fetchall())
    except Exception as e:
        print('ERR', tbl, e)
conn.close()
