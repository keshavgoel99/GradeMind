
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

        # Add misconceptions column to existing databases
    cursor.execute("PRAGMA table_info(rubric_criteria)")
    columns = [column[1] for column in cursor.fetchall()]

    if "misconceptions" not in columns:
        cursor.execute("""
            ALTER TABLE rubric_criteria
            ADD COLUMN misconceptions TEXT DEFAULT ''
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


def create_criterion(
    question_id,
    name,
    description,
    marks,
    keywords,
    misconceptions=""
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO rubric_criteria
        (question_id, criterion_name, description,
         max_marks, keywords, misconceptions)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        question_id,
        name,
        description,
        marks,
        keywords,
        misconceptions
    ))

    connection.commit()
    connection.close()

def get_criteria(question_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT criterion_name, description, max_marks,
               keywords, misconceptions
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


def create_assessment_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessment_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submission_id INTEGER NOT NULL,
            total_suggested_marks REAL NOT NULL,
            status TEXT DEFAULT 'Pending Review',
            final_marks REAL,
            teacher_feedback TEXT,
            assessed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            reviewed_at TIMESTAMP,
            FOREIGN KEY (submission_id)
                REFERENCES student_answers(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS criterion_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id INTEGER NOT NULL,
            criterion_name TEXT NOT NULL,
            max_marks REAL NOT NULL,
            similarity REAL NOT NULL,
            suggested_marks REAL NOT NULL,
            awarded_marks REAL,
            evidence TEXT,
            review_required INTEGER DEFAULT 0,
            FOREIGN KEY (run_id)
                REFERENCES assessment_runs(id)
        )
    """)

    cursor.execute("PRAGMA table_info(criterion_results)")
    columns = [column[1] for column in cursor.fetchall()]

    if "detected_misconceptions" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN detected_misconceptions TEXT DEFAULT ''
        """)

    
    connection.commit()
    connection.close()

def save_assessment(submission_id, results):
    connection = get_connection()
    cursor = connection.cursor()

    total = sum(
        result["suggested_marks"] for result in results
    )

    cursor.execute("""
        INSERT INTO assessment_runs (
            submission_id, total_suggested_marks
        )
        VALUES (?, ?)
    """, (submission_id, total))

    run_id = cursor.lastrowid

    for result in results:
        cursor.execute("""
            INSERT INTO criterion_results (
                run_id,
                criterion_name,
                max_marks,
                similarity,
                suggested_marks,
                evidence,
                review_required,
                detected_misconceptions
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            run_id,
            result["criterion"],
            result["max_marks"],
            result["similarity"],
            result["suggested_marks"],
            result["evidence"],
            int(result["review_required"]),
            ", ".join(result["detected_misconceptions"])
        ))

    connection.commit()
    connection.close()

    return run_id


def get_assessments(status=None):
    connection = get_connection()
    cursor = connection.cursor()

    if status:
        cursor.execute("""
            SELECT ar.id, sa.student_identifier,
                   sa.question_id, ar.total_suggested_marks,
                   ar.status, ar.final_marks, ar.assessed_at
            FROM assessment_runs ar
            JOIN student_answers sa
                ON ar.submission_id = sa.id
            WHERE ar.status = ?
            ORDER BY ar.id DESC
        """, (status,))
    else:
        cursor.execute("""
            SELECT ar.id, sa.student_identifier,
                   sa.question_id, ar.total_suggested_marks,
                   ar.status, ar.final_marks, ar.assessed_at
            FROM assessment_runs ar
            JOIN student_answers sa
                ON ar.submission_id = sa.id
            ORDER BY ar.id DESC
        """)

    records = cursor.fetchall()
    connection.close()

    return records


def get_assessment_details(run_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT criterion_name, max_marks, similarity,
               suggested_marks, awarded_marks,
               evidence, review_required, detected_misconceptions
        FROM criterion_results
        WHERE run_id = ?
        ORDER BY id
    """, (run_id,))

    results = cursor.fetchall()

    cursor.execute("""
        SELECT sa.student_identifier, sa.answer_text,
               sa.question_id, ar.status,
               ar.total_suggested_marks
        FROM assessment_runs ar
        JOIN student_answers sa
            ON ar.submission_id = sa.id
        WHERE ar.id = ?
    """, (run_id,))

    submission = cursor.fetchone()

    connection.close()

    return results, submission


def approve_assessment(run_id, awarded_marks, feedback=""):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT COALESCE(SUM(max_marks), 0)
        FROM criterion_results
        WHERE run_id = ?
    """, (run_id,))

    maximum_marks = cursor.fetchone()[0]

    if awarded_marks < 0 or awarded_marks > maximum_marks:
        connection.close()
        raise ValueError("Final marks exceed allowed limits.")

    cursor.execute("""
        UPDATE criterion_results
        SET awarded_marks = suggested_marks
        WHERE run_id = ?
    """, (run_id,))

    # Individual teacher-edited marks are updated separately
    # before this function is called.

    cursor.execute("""
        UPDATE assessment_runs
        SET final_marks = ?,
            teacher_feedback = ?,
            status = 'Approved',
            reviewed_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (awarded_marks, feedback, run_id))

    connection.commit()
    connection.close()


def update_criterion_marks(run_id, criterion_name, marks):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT max_marks
        FROM criterion_results
        WHERE run_id = ? AND criterion_name = ?
    """, (run_id, criterion_name))

    record = cursor.fetchone()

    if record is None:
        connection.close()
        raise ValueError("Criterion not found.")

    if marks < 0 or marks > record[0]:
        connection.close()
        raise ValueError("Marks outside criterion limits.")

    cursor.execute("""
        UPDATE criterion_results
        SET awarded_marks = ?
        WHERE run_id = ? AND criterion_name = ?
    """, (marks, run_id, criterion_name))

    connection.commit()
    connection.close()


def finalize_assessment(run_id, feedback=""):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT SUM(COALESCE(awarded_marks, suggested_marks)),
               SUM(max_marks)
        FROM criterion_results
        WHERE run_id = ?
    """, (run_id,))

    total, maximum = cursor.fetchone()

    if total is None:
        connection.close()
        raise ValueError("No criterion results found.")

    if total > maximum:
        connection.close()
        raise ValueError("Marks exceed the maximum.")

    cursor.execute("""
        UPDATE assessment_runs
        SET final_marks = ?,
            teacher_feedback = ?,
            status = 'Approved',
            reviewed_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (total, feedback, run_id))

    connection.commit()
    connection.close()

    return total

def get_assessment_history_details(run_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            sa.student_identifier,
            sa.answer_text,
            sa.question_id,
            ar.total_suggested_marks,
            ar.final_marks,
            ar.teacher_feedback,
            ar.assessed_at,
            ar.reviewed_at
        FROM assessment_runs ar
        JOIN student_answers sa ON ar.submission_id = sa.id
        WHERE ar.id = ?
    """, (run_id,))

    assessment = cursor.fetchone()

    cursor.execute("""
        SELECT
            criterion_name,
            max_marks,
            suggested_marks,
            awarded_marks,
            evidence
        FROM criterion_results
        WHERE run_id = ?
        ORDER BY id
    """, (run_id,))

    criteria = cursor.fetchall()

    connection.close()

    return assessment, criteria