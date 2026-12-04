
import sqlite3

DATABASE_NAME = "grademind.db"


def get_connection():
    return sqlite3.connect(DATABASE_NAME)


def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_name TEXT NOT NULL,
            subject TEXT NOT NULL,
            class_name TEXT NOT NULL,
            assessment_mode TEXT NOT NULL,
            total_marks INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


def create_exam(exam_name, subject, class_name,
                assessment_mode, total_marks):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO exams (
            exam_name,
            subject,
            class_name,
            assessment_mode,
            total_marks
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        exam_name,
        subject,
        class_name,
        assessment_mode,
        total_marks
    ))

    connection.commit()
    connection.close()


def get_all_exams():
    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, exam_name, subject, class_name,
               assessment_mode, total_marks, created_at
        FROM exams
        ORDER BY id DESC
    """)

    exams = cursor.fetchall()
    connection.close()

    return exams


def get_exam_count():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM exams")
    count = cursor.fetchone()[0]

    connection.close()
    return count


def create_rubric_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            question_number INTEGER NOT NULL,
            question_text TEXT NOT NULL,
            max_marks REAL NOT NULL,
            FOREIGN KEY (exam_id) REFERENCES exams(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rubric_criteria (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id INTEGER NOT NULL,
            criterion_name TEXT NOT NULL,
            description TEXT,
            max_marks REAL NOT NULL,
            keywords TEXT,
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reference_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id INTEGER NOT NULL,
            answer_text TEXT NOT NULL,
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    """)

    connection.commit()
    connection.close()


def get_exams_for_dropdown():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, exam_name FROM exams
        ORDER BY id DESC
    """)

    exams = cursor.fetchall()
    connection.close()

    return exams


def create_question(exam_id, question_number,
                    question_text, max_marks):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO questions (
            exam_id, question_number,
            question_text, max_marks
        )
        VALUES (?, ?, ?, ?)
    """, (exam_id, question_number, question_text, max_marks))

    connection.commit()
    connection.close()


def get_questions_for_exam(exam_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, question_number, question_text, max_marks
        FROM questions
        WHERE exam_id = ?
        ORDER BY question_number
    """, (exam_id,))

    questions = cursor.fetchall()
    connection.close()

    return questions


def create_criterion(question_id, name,
                     description, marks, keywords):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO rubric_criteria (
            question_id, criterion_name,
            description, max_marks, keywords
        )
        VALUES (?, ?, ?, ?, ?)
    """, (question_id, name, description, marks, keywords))

    connection.commit()
    connection.close()


def get_criteria(question_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT criterion_name, description,
               max_marks, keywords
        FROM rubric_criteria
        WHERE question_id = ?
    """, (question_id,))

    criteria = cursor.fetchall()
    connection.close()

    return criteria


def add_reference_answer(question_id, answer_text):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO reference_answers (
            question_id, answer_text
        )
        VALUES (?, ?)
    """, (question_id, answer_text))

    connection.commit()
    connection.close()


def get_reference_answers(question_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT answer_text
        FROM reference_answers
        WHERE question_id = ?
    """, (question_id,))

    answers = cursor.fetchall()
    connection.close()

    return answers

def submit_student_answer(
    question_id,
    student_identifier,
    answer_text
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO student_answers (
            question_id,
            student_identifier,
            answer_text
        )
        VALUES (?, ?, ?)
    """, (
        question_id,
        student_identifier,
        answer_text
    ))

    connection.commit()
    connection.close()


def get_student_answers(question_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, student_identifier, answer_text,
               status, submitted_at
        FROM student_answers
        WHERE question_id = ?
        ORDER BY id DESC
    """, (question_id,))

    answers = cursor.fetchall()
    connection.close()

    return answers

def create_submission_table():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id INTEGER NOT NULL,
            student_identifier TEXT NOT NULL,
            answer_text TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    """)

    connection.commit()
    connection.close()

