
from contextlib import contextmanager
import json
import sqlite3

DATABASE_NAME = "grademind.db"

SUBMISSION_STATUS_PENDING = "Pending"
SUBMISSION_STATUS_SUBMITTED = "Submitted"
SUBMISSION_STATUS_ASSESSED = "Assessed"
SUBMISSION_STATUS_APPROVED = "Approved"

ASSESSMENT_STATUS_PENDING_REVIEW = "Pending Review"
ASSESSMENT_STATUS_APPROVED = "Approved"

RUBRIC_STATUS_PENDING = "Pending"
RUBRIC_STATUS_APPROVED = "Approved"
RUBRIC_STATUS_CHANGES_REQUESTED = "Changes Requested"

CHANGE_REQUEST_OPEN = "Open"
CHANGE_REQUEST_ADDRESSED = "Addressed"

VALID_ASSESSMENT_MODES = ("Individual", "Collaborative")


def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def _db_tx():
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _create_indexes(cursor):
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_questions_exam_id ON questions(exam_id)",
        "CREATE INDEX IF NOT EXISTS idx_rubric_criteria_question_id ON rubric_criteria(question_id)",
        "CREATE INDEX IF NOT EXISTS idx_reference_answers_question_id ON reference_answers(question_id)",
        "CREATE INDEX IF NOT EXISTS idx_student_answers_question_id ON student_answers(question_id)",
        "CREATE INDEX IF NOT EXISTS idx_student_answers_q_student ON student_answers(question_id, student_identifier)",
        "CREATE INDEX IF NOT EXISTS idx_assessment_runs_submission_id ON assessment_runs(submission_id)",
        "CREATE INDEX IF NOT EXISTS idx_assessment_runs_status ON assessment_runs(status)",
        "CREATE INDEX IF NOT EXISTS idx_criterion_results_run_id ON criterion_results(run_id)",
        "CREATE INDEX IF NOT EXISTS idx_rubric_reviews_exam_version ON rubric_reviews(exam_id, reviewed_version)",
        "CREATE INDEX IF NOT EXISTS idx_change_requests_exam_status ON change_requests(exam_id, status)",
    ]
    for stmt in indexes:
        cursor.execute(stmt)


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
            required_rubric_approvals INTEGER DEFAULT 2,
            rubric_version INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


def create_exam(exam_name, subject, class_name,
                assessment_mode, total_marks, required_approvals=2):
    exam_name = str(exam_name).strip()
    subject = str(subject).strip()
    class_name = str(class_name).strip()
    if not exam_name or not subject or not class_name:
        raise ValueError("Exam name, subject, and class are required.")
    if assessment_mode not in VALID_ASSESSMENT_MODES:
        raise ValueError("Invalid assessment mode.")
    if total_marks <= 0 or required_approvals < 1:
        raise ValueError("Total marks and required approvals must be positive.")
    if assessment_mode == "Individual":
        required_approvals = 1

    with _db_tx() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO exams (
                exam_name,
                subject,
                class_name,
                assessment_mode,
                total_marks,
                required_rubric_approvals
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            exam_name,
            subject,
            class_name,
            assessment_mode,
            total_marks,
            required_approvals
        ))
        return cursor.lastrowid


def get_exam(exam_id):
    with _db_tx() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, exam_name, subject, class_name,
                   assessment_mode, total_marks,
                   required_rubric_approvals, rubric_version, created_at
            FROM exams
            WHERE id = ?
        """, (exam_id,))
        return cursor.fetchone()


def update_exam(exam_id, exam_name, subject, class_name,
                assessment_mode, total_marks, required_approvals=None):
    exam_name = str(exam_name).strip()
    subject = str(subject).strip()
    class_name = str(class_name).strip()
    if not exam_name or not subject or not class_name:
        raise ValueError("Exam name, subject, and class are required.")
    if assessment_mode not in VALID_ASSESSMENT_MODES:
        raise ValueError("Invalid assessment mode.")
    if total_marks <= 0:
        raise ValueError("Total marks must be positive.")

    with _db_tx() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT required_rubric_approvals FROM exams WHERE id = ?", (exam_id,))
        row = cursor.fetchone()
        if not row:
            raise ValueError("Exam not found.")
        if required_approvals is None:
            required_approvals = 1 if assessment_mode == "Individual" else (row[0] or 2)
        elif required_approvals < 1:
            raise ValueError("Required approvals must be positive.")
        if assessment_mode == "Individual":
            required_approvals = 1

        cursor.execute("""
            UPDATE exams
            SET exam_name = ?, subject = ?, class_name = ?,
                assessment_mode = ?, total_marks = ?, required_rubric_approvals = ?
            WHERE id = ?
        """, (exam_name, subject, class_name, assessment_mode, total_marks, required_approvals, exam_id))


def delete_exam(exam_id):
    with _db_tx() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT 1 FROM exams WHERE id = ?", (exam_id,))
        if not cursor.fetchone():
            raise ValueError("Exam not found.")
        cursor.execute("""
            DELETE FROM criterion_results
            WHERE run_id IN (
                SELECT ar.id FROM assessment_runs ar
                JOIN student_answers sa ON ar.submission_id = sa.id
                JOIN questions q ON sa.question_id = q.id
                WHERE q.exam_id = ?
            )
        """, (exam_id,))
        cursor.execute("""
            DELETE FROM assessment_runs
            WHERE submission_id IN (
                SELECT sa.id FROM student_answers sa
                JOIN questions q ON sa.question_id = q.id
                WHERE q.exam_id = ?
            )
        """, (exam_id,))
        cursor.execute("""
            DELETE FROM student_answers
            WHERE question_id IN (SELECT id FROM questions WHERE exam_id = ?)
        """, (exam_id,))
        cursor.execute("""
            DELETE FROM reference_answers
            WHERE question_id IN (SELECT id FROM questions WHERE exam_id = ?)
        """, (exam_id,))
        cursor.execute("""
            DELETE FROM rubric_criteria
            WHERE question_id IN (SELECT id FROM questions WHERE exam_id = ?)
        """, (exam_id,))
        cursor.execute("DELETE FROM questions WHERE exam_id = ?", (exam_id,))
        cursor.execute("DELETE FROM change_requests WHERE exam_id = ?", (exam_id,))
        cursor.execute("DELETE FROM rubric_reviews WHERE exam_id = ?", (exam_id,))
        cursor.execute("DELETE FROM exams WHERE id = ?", (exam_id,))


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
    question_text = str(question_text).strip()
    if question_number < 1 or not question_text or max_marks <= 0:
        raise ValueError("Valid question number, text, and positive max marks are required.")

    with _db_tx() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT 1 FROM exams WHERE id = ?", (exam_id,))
        if not cursor.fetchone():
            raise ValueError("Exam not found.")
        cursor.execute(
            "SELECT 1 FROM questions WHERE exam_id = ? AND question_number = ?",
            (exam_id, question_number),
        )
        if cursor.fetchone():
            raise ValueError(f"Question {question_number} already exists for this exam.")

        cursor.execute("""
            INSERT INTO questions (
                exam_id, question_number,
                question_text, max_marks
            )
            VALUES (?, ?, ?, ?)
        """, (exam_id, question_number, question_text, max_marks))
        question_id = cursor.lastrowid
        cursor.execute(
            "UPDATE exams SET rubric_version = COALESCE(rubric_version, 1) + 1 WHERE id = ?",
            (exam_id,),
        )
        return question_id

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
    if not str(name).strip() or marks <= 0:
        raise ValueError("Criterion name and positive marks are required.")

    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        "SELECT exam_id, max_marks FROM questions WHERE id = ?",
        (question_id,)
    )
    exam_row = cursor.fetchone()

    if not exam_row:
        connection.close()
        raise ValueError("Question not found.")

    exam_id, question_max = exam_row
    cursor.execute(
        "SELECT COALESCE(SUM(max_marks), 0) FROM rubric_criteria WHERE question_id = ?",
        (question_id,)
    )
    if cursor.fetchone()[0] + marks > question_max:
        connection.close()
        raise ValueError("Allocated marks cannot exceed the question's maximum marks.")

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
    mark_rubric_changed(exam_id)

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


def get_criteria_with_ids(question_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            id,
            criterion_name,
            description,
            max_marks,
            keywords,
            misconceptions
        FROM rubric_criteria
        WHERE question_id = ?
        ORDER BY id
    """, (question_id,))

    criteria = cursor.fetchall()
    connection.close()
    return criteria

def add_reference_answer(question_id, answer_text):
    if not str(answer_text).strip():
        raise ValueError("Reference answer cannot be empty.")
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        "SELECT exam_id FROM questions WHERE id = ?",
        (question_id,)
    )
    exam_row = cursor.fetchone()

    if not exam_row:
        connection.close()
        raise ValueError("Question not found.")

    exam_id = exam_row[0]

    cursor.execute("""
        INSERT INTO reference_answers (
            question_id, answer_text
        )
        VALUES (?, ?)
    """, (question_id, answer_text))

    connection.commit()
    connection.close()
    mark_rubric_changed(exam_id)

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
    answer_text,
    allow_resubmit=False
):
    student_identifier = str(student_identifier).strip()
    answer_text = str(answer_text).strip()
    if not student_identifier or not answer_text:
        raise ValueError("Student identifier and answer text are required.")

    with _db_tx() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT 1 FROM questions WHERE id = ?", (question_id,))
        if not cursor.fetchone():
            raise ValueError("Question not found.")

        cursor.execute("""
            SELECT id, status FROM student_answers
            WHERE question_id = ? AND LOWER(TRIM(student_identifier)) = LOWER(?)
            ORDER BY id DESC LIMIT 1
        """, (question_id, student_identifier))
        existing = cursor.fetchone()
        if existing:
            if existing[1] == SUBMISSION_STATUS_APPROVED:
                raise ValueError("Cannot resubmit after assessment has been approved.")
            if not allow_resubmit:
                raise ValueError("A submission for this student and question already exists.")
            cursor.execute("""
                UPDATE student_answers
                SET answer_text = ?, status = ?, submitted_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (answer_text, SUBMISSION_STATUS_PENDING, existing[0]))
            return existing[0]

        cursor.execute("""
            INSERT INTO student_answers (
                question_id,
                student_identifier,
                answer_text,
                status
            )
            VALUES (?, ?, ?, ?)
        """, (
            question_id,
            student_identifier,
            answer_text,
            SUBMISSION_STATUS_PENDING
        ))
        return cursor.lastrowid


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

    cursor.execute("PRAGMA table_info(assessment_runs)")
    run_columns = [column[1] for column in cursor.fetchall()]

    if "rubric_version" not in run_columns:
        cursor.execute("""
            ALTER TABLE assessment_runs
            ADD COLUMN rubric_version INTEGER DEFAULT 1
        """)

    if "approved_by" not in run_columns:
        cursor.execute("""
            ALTER TABLE assessment_runs
            ADD COLUMN approved_by TEXT DEFAULT ''
        """)

    cursor.execute("PRAGMA table_info(criterion_results)")
    columns = [column[1] for column in cursor.fetchall()]

    if "criterion_id" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN criterion_id INTEGER
        """)

    if "concept_coverage" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN concept_coverage REAL
        """)

    if "detected_misconceptions" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN detected_misconceptions TEXT DEFAULT ''
        """)

    if "detected_contradictions" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN detected_contradictions TEXT DEFAULT ''
        """)

    # Add columns for concept-level explainability
    if "matched_keywords" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN matched_keywords TEXT DEFAULT ''
        """)

    if "partially_matched_keywords" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN partially_matched_keywords TEXT DEFAULT ''
        """)

    if "missing_keywords" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN missing_keywords TEXT DEFAULT ''
        """)
        
    if "reference_coverage" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN reference_coverage REAL
        """)

    if "reference_consensus_coverage" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN reference_consensus_coverage REAL
        """)

    if "reference_unique_coverage" not in columns:
        cursor.execute("""
            ALTER TABLE criterion_results
            ADD COLUMN reference_unique_coverage REAL
        """)
    connection.commit()
    connection.close()

def _check_rubric_approved_cursor(cursor, exam_id):
    cursor.execute("""
        SELECT assessment_mode, required_rubric_approvals, rubric_version
        FROM exams WHERE id = ?
    """, (exam_id,))
    exam = cursor.fetchone()
    if not exam:
        raise ValueError("Exam not found.")
    assessment_mode, required_approvals, current_version = exam
    required_approvals = required_approvals or 2
    current_version = current_version or 1
    if assessment_mode != "Collaborative":
        return current_version
    cursor.execute("""
        SELECT
            COUNT(CASE WHEN decision = 'Approved' THEN 1 END),
            COUNT(CASE WHEN decision = 'Request Changes' THEN 1 END)
        FROM rubric_reviews
        WHERE exam_id = ? AND reviewed_version = ?
    """, (exam_id, current_version))
    approved_count, change_requests = cursor.fetchone()
    if change_requests > 0 or approved_count < required_approvals:
        raise ValueError("Rubric has not completed required teacher approvals.")
    return current_version


def save_assessment(submission_id, results):
    if not results:
        raise ValueError("Cannot save empty assessment results.")

    with _db_tx() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT sa.status, q.exam_id
            FROM student_answers sa
            JOIN questions q ON sa.question_id = q.id
            WHERE sa.id = ?
        """, (submission_id,))
        sub_row = cursor.fetchone()
        if not sub_row:
            raise ValueError("Submission not found.")
        if sub_row[0] == SUBMISSION_STATUS_APPROVED:
            raise ValueError("Cannot reassess an already approved submission.")

        rubric_version = _check_rubric_approved_cursor(cursor, sub_row[1])
        total = round(sum(float(result["suggested_marks"]) for result in results), 2)

        cursor.execute("""
            INSERT INTO assessment_runs (
                submission_id, total_suggested_marks, status, rubric_version
            )
            VALUES (?, ?, ?, ?)
        """, (submission_id, total, ASSESSMENT_STATUS_PENDING_REVIEW, rubric_version))

        run_id = cursor.lastrowid

        for result in results:
            contradictions = result.get("detected_contradictions", [])
            contradictions_json = json.dumps(contradictions) if contradictions else ""
            cursor.execute("""
                INSERT INTO criterion_results
                (
                    run_id,
                    criterion_id,
                    criterion_name,
                    max_marks,
                    similarity,
                    concept_coverage,
                    suggested_marks,
                    evidence,
                    review_required,
                    detected_misconceptions,
                    detected_contradictions,
                    matched_keywords,
                    partially_matched_keywords,
                    missing_keywords,
                    reference_coverage,
                    reference_consensus_coverage,
                    reference_unique_coverage
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                result.get("criterion_id"),
                result["criterion"],
                result["max_marks"],
                result["similarity"],
                result.get("concept_coverage"),
                result["suggested_marks"],
                result["evidence"],
                int(result["review_required"]),
                ", ".join(result.get("detected_misconceptions", [])),
                contradictions_json,
                ", ".join(result.get("matched_keywords", [])),
                ", ".join(result.get("partially_matched_keywords", [])),
                ", ".join(result.get("missing_keywords", [])),
                result.get("reference_coverage"),
                result.get("reference_consensus_coverage"),
                result.get("reference_unique_coverage")
            ))

        cursor.execute(
            "UPDATE student_answers SET status = ? WHERE id = ?",
            (SUBMISSION_STATUS_ASSESSED, submission_id)
        )

        return run_id


def get_assessment_counts():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        SELECT
            COUNT(*),
            COUNT(CASE WHEN status = 'Pending Review' THEN 1 END)
        FROM assessment_runs
    """)
    total, pending = cursor.fetchone()
    connection.close()
    return total, pending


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
    SELECT
        criterion_name,
        max_marks,
        similarity,
        suggested_marks,
        awarded_marks,
        evidence,
        review_required,
        detected_misconceptions,
        matched_keywords,
        partially_matched_keywords,
        missing_keywords,
        reference_coverage,
        reference_consensus_coverage,
        reference_unique_coverage
    FROM criterion_results
    WHERE run_id = ?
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


def approve_assessment(run_id, awarded_marks, feedback="", reviewer_name=None):
    if reviewer_name is not None and not str(reviewer_name).strip():
        raise ValueError("Reviewer name cannot be empty.")

    with _db_tx() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT ar.status, q.exam_id
            FROM assessment_runs ar
            JOIN student_answers sa ON ar.submission_id = sa.id
            JOIN questions q ON sa.question_id = q.id
            WHERE ar.id = ?
        """, (run_id,))
        run_row = cursor.fetchone()
        if not run_row:
            raise ValueError("Assessment run not found.")
        if run_row[0] == ASSESSMENT_STATUS_APPROVED:
            raise ValueError("Assessment has already been approved.")
        _check_rubric_approved_cursor(cursor, run_row[1])

        cursor.execute("""
            SELECT COALESCE(SUM(max_marks), 0)
            FROM criterion_results
            WHERE run_id = ?
        """, (run_id,))
        maximum_marks = cursor.fetchone()[0]

        if awarded_marks < 0 or awarded_marks > maximum_marks:
            raise ValueError("Final marks exceed allowed limits.")

        cursor.execute("""
            UPDATE criterion_results
            SET awarded_marks = COALESCE(awarded_marks, suggested_marks)
            WHERE run_id = ?
        """, (run_id,))

        cursor.execute("""
            UPDATE assessment_runs
            SET final_marks = ?,
                teacher_feedback = ?,
                approved_by = ?,
                status = ?,
                reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (awarded_marks, feedback, (reviewer_name or "").strip(), ASSESSMENT_STATUS_APPROVED, run_id))

        cursor.execute("""
            UPDATE student_answers
            SET status = ?
            WHERE id = (SELECT submission_id FROM assessment_runs WHERE id = ?)
        """, (SUBMISSION_STATUS_APPROVED, run_id))


def update_criterion_marks(run_id, criterion_name, marks):
    with _db_tx() as connection:
        cursor = connection.cursor()

        cursor.execute("SELECT status FROM assessment_runs WHERE id = ?", (run_id,))
        run_row = cursor.fetchone()
        if not run_row:
            raise ValueError("Assessment run not found.")
        if run_row[0] == ASSESSMENT_STATUS_APPROVED:
            raise ValueError("Cannot modify marks of an approved assessment.")

        cursor.execute("""
            SELECT max_marks
            FROM criterion_results
            WHERE run_id = ? AND criterion_name = ?
        """, (run_id, criterion_name))

        record = cursor.fetchone()

        if record is None:
            raise ValueError("Criterion not found.")

        if marks < 0 or marks > record[0]:
            raise ValueError("Marks outside criterion limits.")

        cursor.execute("""
            UPDATE criterion_results
            SET awarded_marks = ?
            WHERE run_id = ? AND criterion_name = ?
        """, (marks, run_id, criterion_name))


def finalize_assessment(run_id, feedback="", reviewer_name=None):
    if reviewer_name is not None and not str(reviewer_name).strip():
        raise ValueError("Reviewer name cannot be empty.")

    with _db_tx() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT ar.status, q.exam_id
            FROM assessment_runs ar
            JOIN student_answers sa ON ar.submission_id = sa.id
            JOIN questions q ON sa.question_id = q.id
            WHERE ar.id = ?
        """, (run_id,))
        run_row = cursor.fetchone()
        if not run_row:
            raise ValueError("Assessment run not found.")
        if run_row[0] == ASSESSMENT_STATUS_APPROVED:
            raise ValueError("Assessment has already been approved.")
        _check_rubric_approved_cursor(cursor, run_row[1])

        cursor.execute("""
            SELECT SUM(COALESCE(awarded_marks, suggested_marks)),
                   SUM(max_marks)
            FROM criterion_results
            WHERE run_id = ?
        """, (run_id,))

        total, maximum = cursor.fetchone()

        if total is None:
            raise ValueError("No criterion results found.")

        if total < 0 or total > maximum:
            raise ValueError("Marks exceed the maximum.")

        cursor.execute("""
            UPDATE criterion_results
            SET awarded_marks = COALESCE(awarded_marks, suggested_marks)
            WHERE run_id = ?
        """, (run_id,))

        cursor.execute("""
            UPDATE assessment_runs
            SET final_marks = ?,
                teacher_feedback = ?,
                approved_by = ?,
                status = ?,
                reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (total, feedback, (reviewer_name or "").strip(), ASSESSMENT_STATUS_APPROVED, run_id))

        cursor.execute("""
            UPDATE student_answers
            SET status = ?
            WHERE id = (SELECT submission_id FROM assessment_runs WHERE id = ?)
        """, (SUBMISSION_STATUS_APPROVED, run_id))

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
            evidence,
            reference_coverage,
            reference_consensus_coverage,
            reference_unique_coverage
        FROM criterion_results
        WHERE run_id = ?
        ORDER BY id
    """, (run_id,))

    criteria = cursor.fetchall()

    connection.close()

    return assessment, criteria


def create_collaboration_tables():
    connection = get_connection()
    cursor = connection.cursor()

    # Store teacher reviews and decisions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rubric_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            teacher_name TEXT NOT NULL,
            decision TEXT NOT NULL,
            comments TEXT DEFAULT '',
            reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (exam_id) REFERENCES exams(id),
            UNIQUE (exam_id, teacher_name)
        )
    """)

    # Add approval requirement to existing exams table
    cursor.execute("PRAGMA table_info(exams)")
    columns = [column[1] for column in cursor.fetchall()]

    if "required_rubric_approvals" not in columns:
        cursor.execute("""
            ALTER TABLE exams
            ADD COLUMN required_rubric_approvals INTEGER DEFAULT 2
        """)

        # Track the current version of each exam's rubric
    cursor.execute("PRAGMA table_info(exams)")
    exam_columns = [column[1] for column in cursor.fetchall()]

    if "rubric_version" not in exam_columns:
        cursor.execute("""
            ALTER TABLE exams
            ADD COLUMN rubric_version INTEGER DEFAULT 1
        """)

    # Record which rubric version each teacher reviewed
    cursor.execute("PRAGMA table_info(rubric_reviews)")
    review_columns = [column[1] for column in cursor.fetchall()]

    if "reviewed_version" not in review_columns:
        cursor.execute("""
            ALTER TABLE rubric_reviews
            ADD COLUMN reviewed_version INTEGER DEFAULT 0
        """)

    cursor.execute("PRAGMA table_info(rubric_reviews)")
    review_columns = [column[1] for column in cursor.fetchall()]

    if "change_category" not in review_columns:
        cursor.execute("""
            ALTER TABLE rubric_reviews
            ADD COLUMN change_category TEXT DEFAULT 'General'
        """)


    cursor.execute("""
        CREATE TABLE IF NOT EXISTS change_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            teacher_name TEXT NOT NULL,
            rubric_version INTEGER NOT NULL,
            category TEXT NOT NULL,
            comments TEXT NOT NULL,
            status TEXT DEFAULT 'Open',
            resolution_notes TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            FOREIGN KEY (exam_id) REFERENCES exams(id)
        )
    """)

    _create_indexes(cursor)
    connection.commit()
    connection.close()


def submit_rubric_review(
    exam_id,
    teacher_name,
    decision,
    comments="",
    change_category="General"
):
    teacher_name = teacher_name.strip()
    comments = comments.strip()

    if not teacher_name:
        raise ValueError("Teacher name is required.")

    if decision not in ("Approved", "Request Changes"):
        raise ValueError("Invalid review decision.")

    if decision == "Request Changes" and not comments:
        raise ValueError("Please explain what needs to change.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT rubric_version FROM exams WHERE id = ?",
            (exam_id,)
        )

        exam = cursor.fetchone()

        if not exam:
            raise ValueError("Exam not found.")

        current_version = exam[0] or 1

        # Find an existing review by this teacher.
        # Case-insensitive comparison prevents Alice/alice
        # from being counted as two different teachers.
        cursor.execute("""
            SELECT id, teacher_name
            FROM rubric_reviews
            WHERE exam_id = ?
            AND LOWER(TRIM(teacher_name)) = LOWER(TRIM(?))
        """, (exam_id, teacher_name))

        existing_review = cursor.fetchone()

        if existing_review:
            review_id = existing_review[0]

            cursor.execute("""
                UPDATE rubric_reviews
                SET decision = ?,
                    comments = ?,
                    reviewed_version = ?,
                    change_category = ?,
                    reviewed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                decision,
                comments,
                current_version,
                change_category,
                review_id
            ))

        else:
            cursor.execute("""
                INSERT INTO rubric_reviews (
                    exam_id,
                    teacher_name,
                    decision,
                    comments,
                    reviewed_version,
                    change_category
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                exam_id,
                teacher_name,
                decision,
                comments,
                current_version,
                change_category
            ))

        # Handle change requests without creating duplicates.
        if decision == "Request Changes":

            cursor.execute("""
                SELECT id
                FROM change_requests
                WHERE exam_id = ?
                AND LOWER(TRIM(teacher_name)) = LOWER(TRIM(?))
                AND rubric_version = ?
                AND status = 'Open'
                ORDER BY id DESC
                LIMIT 1
            """, (
                exam_id,
                teacher_name,
                current_version
            ))

            existing_request = cursor.fetchone()

            if existing_request:
                # Update the existing open request.
                cursor.execute("""
                    UPDATE change_requests
                    SET category = ?,
                        comments = ?
                    WHERE id = ?
                """, (
                    change_category,
                    comments,
                    existing_request[0]
                ))

            else:
                # Create a request only if one doesn't already exist.
                cursor.execute("""
                    INSERT INTO change_requests (
                        exam_id,
                        teacher_name,
                        rubric_version,
                        category,
                        comments
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    exam_id,
                    teacher_name,
                    current_version,
                    change_category,
                    comments
                ))

        else:
            # If the teacher changes their decision to Approved,
            # close their previous open requests for this exam.
            cursor.execute("""
                UPDATE change_requests
                SET status = 'Addressed',
                    resolution_notes =
                        'Withdrawn by teacher after submitting approval.',
                    resolved_at = CURRENT_TIMESTAMP
                WHERE exam_id = ?
                AND LOWER(TRIM(teacher_name)) = LOWER(TRIM(?))
                AND status = 'Open'
            """, (exam_id, teacher_name))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def get_rubric_reviews(exam_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT teacher_name, decision, comments, change_category, reviewed_at, reviewed_version
        FROM rubric_reviews
        WHERE exam_id = ?
        ORDER BY reviewed_at DESC
    """, (exam_id,))

    reviews = cursor.fetchall()
    connection.close()
    return reviews

def get_rubric_approval_status(exam_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT assessment_mode,
               required_rubric_approvals,
               rubric_version
        FROM exams
        WHERE id = ?
    """, (exam_id,))

    exam = cursor.fetchone()

    if not exam:
        connection.close()
        raise ValueError("Exam not found.")

    assessment_mode, required_approvals, current_version = exam
    required_approvals = required_approvals or 2
    current_version = current_version or 1

    cursor.execute("""
        SELECT
            COUNT(CASE WHEN decision = 'Approved' THEN 1 END),
            COUNT(CASE WHEN decision = 'Request Changes' THEN 1 END)
        FROM rubric_reviews
        WHERE exam_id = ? AND reviewed_version = ?
    """, (exam_id, current_version))

    approved_count, change_requests = cursor.fetchone()
    connection.close()

    if assessment_mode != "Collaborative":
        status = "Approved"
    elif change_requests > 0:
        status = "Changes Requested"
    elif approved_count >= required_approvals:
        status = "Approved"
    else:
        status = "Pending"

    return {
        "status": status,
        "approved_count": approved_count,
        "required_approvals": required_approvals,
        "change_requests": change_requests,
        "rubric_version": current_version
    }

def mark_rubric_changed(exam_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE exams
        SET rubric_version = COALESCE(rubric_version, 1) + 1
        WHERE id = ?
    """, (exam_id,))

    connection.commit()
    connection.close()


def update_criterion(
    criterion_id,
    name,
    description,
    marks,
    keywords,
    misconceptions=""
):
    if not str(name).strip() or marks <= 0:
        raise ValueError("Criterion name and positive marks are required.")

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT q.exam_id, q.id, q.max_marks
        FROM rubric_criteria rc
        JOIN questions q ON rc.question_id = q.id
        WHERE rc.id = ?
    """, (criterion_id,))

    exam = cursor.fetchone()

    if not exam:
        connection.close()
        raise ValueError("Criterion not found.")

    exam_id, question_id, question_max = exam
    cursor.execute(
        "SELECT COALESCE(SUM(max_marks), 0) FROM rubric_criteria WHERE question_id = ? AND id != ?",
        (question_id, criterion_id)
    )
    if cursor.fetchone()[0] + marks > question_max:
        connection.close()
        raise ValueError("Updated criteria marks exceed the question's maximum marks.")

    cursor.execute("""
        UPDATE rubric_criteria
        SET criterion_name = ?,
            description = ?,
            max_marks = ?,
            keywords = ?,
            misconceptions = ?
        WHERE id = ?
    """, (
        name,
        description,
        marks,
        keywords,
        misconceptions,
        criterion_id
    ))

    connection.commit()
    connection.close()

    mark_rubric_changed(exam_id)


def update_question(question_id, question_number, question_text, max_marks):
    question_text = str(question_text).strip()
    if question_number < 1 or not question_text or max_marks <= 0:
        raise ValueError("Valid question number, text, and positive max marks are required.")

    with _db_tx() as connection:
        cursor = connection.cursor()

        cursor.execute("SELECT exam_id FROM questions WHERE id = ?", (question_id,))
        exam = cursor.fetchone()
        if not exam:
            raise ValueError("Question not found.")
        exam_id = exam[0]

        cursor.execute(
            "SELECT 1 FROM questions WHERE exam_id = ? AND question_number = ? AND id != ?",
            (exam_id, question_number, question_id),
        )
        if cursor.fetchone():
            raise ValueError(f"Question {question_number} already exists for this exam.")

        cursor.execute(
            "SELECT COALESCE(SUM(max_marks), 0) FROM rubric_criteria WHERE question_id = ?",
            (question_id,),
        )
        if max_marks < cursor.fetchone()[0]:
            raise ValueError("Question max marks cannot be less than allocated criteria marks.")

        cursor.execute("""
            UPDATE questions
            SET question_number = ?,
                question_text = ?,
                max_marks = ?
            WHERE id = ?
        """, (question_number, question_text, max_marks, question_id))

        cursor.execute(
            "UPDATE exams SET rubric_version = COALESCE(rubric_version, 1) + 1 WHERE id = ?",
            (exam_id,),
        )


def delete_question(question_id):
    with _db_tx() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT exam_id FROM questions WHERE id = ?", (question_id,))
        row = cursor.fetchone()
        if not row:
            raise ValueError("Question not found.")
        exam_id = row[0]
        cursor.execute("""
            DELETE FROM criterion_results
            WHERE run_id IN (
                SELECT ar.id FROM assessment_runs ar
                JOIN student_answers sa ON ar.submission_id = sa.id
                WHERE sa.question_id = ?
            )
        """, (question_id,))
        cursor.execute("""
            DELETE FROM assessment_runs
            WHERE submission_id IN (SELECT id FROM student_answers WHERE question_id = ?)
        """, (question_id,))
        cursor.execute("DELETE FROM student_answers WHERE question_id = ?", (question_id,))
        cursor.execute("DELETE FROM reference_answers WHERE question_id = ?", (question_id,))
        cursor.execute("DELETE FROM rubric_criteria WHERE question_id = ?", (question_id,))
        cursor.execute("DELETE FROM questions WHERE id = ?", (question_id,))
        cursor.execute(
            "UPDATE exams SET rubric_version = COALESCE(rubric_version, 1) + 1 WHERE id = ?",
            (exam_id,),
        )


def delete_criterion(criterion_id):
    with _db_tx() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT q.exam_id FROM rubric_criteria rc
            JOIN questions q ON rc.question_id = q.id
            WHERE rc.id = ?
        """, (criterion_id,))
        row = cursor.fetchone()
        if not row:
            raise ValueError("Criterion not found.")
        cursor.execute("DELETE FROM rubric_criteria WHERE id = ?", (criterion_id,))
        cursor.execute(
            "UPDATE exams SET rubric_version = COALESCE(rubric_version, 1) + 1 WHERE id = ?",
            (row[0],),
        )


def delete_reference_answer(reference_id):
    with _db_tx() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT q.exam_id FROM reference_answers ra
            JOIN questions q ON ra.question_id = q.id
            WHERE ra.id = ?
        """, (reference_id,))
        row = cursor.fetchone()
        if not row:
            raise ValueError("Reference answer not found.")
        cursor.execute("DELETE FROM reference_answers WHERE id = ?", (reference_id,))
        cursor.execute(
            "UPDATE exams SET rubric_version = COALESCE(rubric_version, 1) + 1 WHERE id = ?",
            (row[0],),
        )


def get_reference_answers_with_ids(question_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, answer_text
        FROM reference_answers
        WHERE question_id = ?
        ORDER BY id
    """, (question_id,))

    answers = cursor.fetchall()
    connection.close()
    return answers


def update_reference_answer(reference_id, answer_text):
    if not str(answer_text).strip():
        raise ValueError("Reference answer cannot be empty.")
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT q.exam_id
        FROM reference_answers ra
        JOIN questions q ON ra.question_id = q.id
        WHERE ra.id = ?
    """, (reference_id,))

    exam = cursor.fetchone()

    if not exam:
        connection.close()
        raise ValueError("Reference answer not found.")

    exam_id = exam[0]

    cursor.execute("""
        UPDATE reference_answers
        SET answer_text = ?
        WHERE id = ?
    """, (answer_text, reference_id))

    connection.commit()
    connection.close()

    mark_rubric_changed(exam_id)

def get_change_requests(exam_id, status=None):
    connection = get_connection()
    cursor = connection.cursor()

    query = """
        SELECT
            id,
            teacher_name,
            rubric_version,
            category,
            comments,
            status,
            resolution_notes,
            created_at
        FROM change_requests
        WHERE exam_id = ?
    """

    params = [exam_id]

    if status:
        query += " AND status = ?"
        params.append(status)

    query += " ORDER BY created_at DESC"

    cursor.execute(query, params)
    requests = cursor.fetchall()

    connection.close()
    return requests

def resolve_change_request(request_id, resolution_notes=""):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE change_requests
        SET status = 'Addressed',
            resolution_notes = ?,
            resolved_at = CURRENT_TIMESTAMP
        WHERE id = ? AND status = 'Open'
    """, (resolution_notes, request_id))

    updated = cursor.rowcount

    connection.commit()
    connection.close()

    if updated == 0:
        raise ValueError("Open change request not found.")