import sqlite3
import os
from config import DB_PATH

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Files table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_type TEXT,
            domain TEXT,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Quizzes table (Stores generated question banks metadata)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id INTEGER,
            quiz_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (file_id) REFERENCES files (id)
        )
    ''')
    
    # Questions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER,
            question_text TEXT NOT NULL,
            options TEXT, -- JSON string for MCQ options
            correct_answer TEXT NOT NULL,
            question_type TEXT, -- MCQ, True-False, Short Answer
            difficulty TEXT,
            FOREIGN KEY (quiz_id) REFERENCES quizzes (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def save_file_metadata(filename, file_path, file_type, domain):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO files (filename, file_path, file_type, domain)
        VALUES (?, ?, ?, ?)
    ''', (filename, file_path, file_type, domain))
    file_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return file_id

def save_quiz(file_id, quiz_name, questions_data):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('INSERT INTO quizzes (file_id, quiz_name) VALUES (?, ?)', (file_id, quiz_name))
    quiz_id = cursor.lastrowid
    
    for q in questions_data:
        import json
        options_json = json.dumps(q.get("options")) if q.get("options") else None
        cursor.execute('''
            INSERT INTO questions (quiz_id, question_text, options, correct_answer, question_type, difficulty)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (quiz_id, q["question"], options_json, q["correct_answer"], q["type"], q.get("difficulty", "medium")))
    
    conn.commit()
    conn.close()
    return quiz_id

def get_all_quizzes():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM quizzes ORDER BY created_at DESC')
    quizzes = cursor.fetchall()
    conn.close()
    return quizzes

def get_questions_for_quiz(quiz_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM questions WHERE quiz_id = ?', (quiz_id,))
    questions = cursor.fetchall()
    conn.close()
    return questions

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
