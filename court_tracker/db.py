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
    conn.commit()
    conn.close()

def add_case(title, comment, url):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO cases (title, comment, url, last_status, last_date, last_checked)
            VALUES (?, ?, ?, ?, ?, NULL)
        ''', (title, comment, url, '', ''))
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

def update_case_details(case_id, title, comment, url):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE cases
        SET title = ?, comment = ?, url = ?
        WHERE id = ?
    ''', (title, comment, url, case_id))
    conn.commit()
    conn.close()

def delete_case(case_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM cases WHERE id = ?', (case_id,))
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized.")
