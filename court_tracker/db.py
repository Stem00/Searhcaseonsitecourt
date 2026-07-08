import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cases.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            comment TEXT,
            url TEXT NOT NULL UNIQUE,
            last_status TEXT,
            last_date TEXT,
            last_checked TIMESTAMP
        )
    ''')

    # Migrations
    columns = [col[1] for col in cursor.execute("PRAGMA table_info(cases)").fetchall()]

    if 'is_archived' not in columns:
        cursor.execute('ALTER TABLE cases ADD COLUMN is_archived INTEGER DEFAULT 0')
    if 'parent_id' not in columns:
        cursor.execute('ALTER TABLE cases ADD COLUMN parent_id INTEGER DEFAULT NULL')
    if 'link_type' not in columns:
        cursor.execute('ALTER TABLE cases ADD COLUMN link_type TEXT DEFAULT NULL')

    conn.commit()
    conn.close()

def add_case(title, comment, url, parent_id=None, link_type=None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO cases (title, comment, url, last_status, last_date, last_checked, parent_id, link_type, is_archived)
            VALUES (?, ?, ?, ?, ?, NULL, ?, ?, 0)
        ''', (title, comment, url, '', '', parent_id, link_type))
        conn.commit()
    except sqlite3.IntegrityError:
        pass # URL already exists
    finally:
        conn.close()

def get_all_cases():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM cases')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def update_case_info(case_id, status, date, checked_time):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE cases
        SET last_status = ?, last_date = ?, last_checked = ?
        WHERE id = ?
    ''', (status, date, checked_time, case_id))
    conn.commit()
    conn.close()

def update_case_details(case_id, title, comment, url, parent_id=None, link_type=None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE cases
        SET title = ?, comment = ?, url = ?, parent_id = ?, link_type = ?
        WHERE id = ?
    ''', (title, comment, url, parent_id, link_type, case_id))
    conn.commit()
    conn.close()

def set_case_archived(case_id, is_archived):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE cases
        SET is_archived = ?
        WHERE id = ?
    ''', (1 if is_archived else 0, case_id))
    conn.commit()
    conn.close()

def delete_case(case_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # When deleting a case, we should probably also handle its children?
    # Or just set their parent_id to null. For simplicity, we just delete the case.
    # To keep it simple, let's just delete the case itself. The children will still exist but parent_id won't point to an existing case.
    # Optionally:
    cursor.execute('UPDATE cases SET parent_id = NULL WHERE parent_id = ?', (case_id,))
    cursor.execute('DELETE FROM cases WHERE id = ?', (case_id,))
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized.")
