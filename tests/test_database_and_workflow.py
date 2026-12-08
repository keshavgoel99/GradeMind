import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
from modules.analytics import get_institutional_analytics


class DatabaseAndWorkflowTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self._tmp.name) / "test_grademind.db")
        self._patcher = patch.object(database, "DATABASE_NAME", self.db_path)
        self._patcher.start()
        database.initialize_database()
        database.create_rubric_tables()
        database.create_submission_table()
        database.create_assessment_tables()
        database.create_collaboration_tables()

    def tearDown(self):
        self._patcher.stop()
        self._tmp.cleanup()

    def _seed_exam_question_criterion(self, mode="Individual", approvals=1):
        exam_id = database.create_exam("Midterm", "CS", "Sem 1", mode, 100, approvals)
        q_id = database.create_question(exam_id, 1, "Explain RAM.", 10.0)
        database.create_criterion(q_id, "Definition", "Defines RAM", 10.0, "volatile, memory")
        return exam_id, q_id

    def test_old_schema_migration_preserves_data(self):
        legacy_db = str(Path(self._tmp.name) / "legacy.db")
        conn = sqlite3.connect(legacy_db)
        conn.execute("""
            CREATE TABLE exams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                exam_name TEXT NOT NULL,
                subject TEXT NOT NULL,
                class_name TEXT NOT NULL,
                assessment_mode TEXT NOT NULL,
                total_marks INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute(
            "INSERT INTO exams (exam_name, subject, class_name, assessment_mode, total_marks) "
            "VALUES ('Old Exam', 'Math', 'Sem 2', 'Individual', 50)"
        )
        conn.commit()
        conn.close()

        with patch.object(database, "DATABASE_NAME", legacy_db):
            database.initialize_database()
            database.create_rubric_tables()
            database.create_submission_table()
            database.create_assessment_tables()
            database.create_collaboration_tables()

            exams = database.get_all_exams()
            self.assertEqual(len(exams), 1)
            self.assertEqual(exams[0][1], "Old Exam")
            exam = database.get_exam(exams[0][0])
            self.assertIsNotNone(exam[6])  # required_rubric_approvals
            self.assertEqual(exam[7], 1)    # rubric_version

    def test_exam_and_question_validation_and_crud(self):
        with self.assertRaises(ValueError):
            database.create_exam("", "CS", "Sem 1", "Individual", 100)
        with self.assertRaises(ValueError):
            database.create_exam("Midterm", "CS", "Sem 1", "InvalidMode", 100)
        with self.assertRaises(ValueError):
            database.create_exam("Midterm", "CS", "Sem 1", "Individual", 0)

        exam_id, q_id = self._seed_exam_question_criterion()
        database.update_exam(exam_id, "Midterm Updated", "CS", "Sem 2", "Collaborative", 80, 3)
        self.assertEqual(database.get_exam(exam_id)[1], "Midterm Updated")

        with self.assertRaises(ValueError):
            database.create_question(exam_id, 1, "Duplicate num", 10.0)
        with self.assertRaises(ValueError):
            database.update_question(q_id, 1, "Explain RAM.", 5.0)  # < allocated 10.0

        database.delete_exam(exam_id)
        self.assertIsNone(database.get_exam(exam_id))

    def test_criterion_allocation_and_updates(self):
        exam_id = database.create_exam("Midterm", "CS", "Sem 1", "Individual", 100)
        q_id = database.create_question(exam_id, 1, "Explain RAM.", 10.0)
        database.create_criterion(q_id, "C1", "Part 1", 6.0, "volatile")
        with self.assertRaises(ValueError):
            database.create_criterion(q_id, "C2", "Part 2", 5.0, "memory")

        c_id = database.get_criteria_with_ids(q_id)[0][0]
        database.update_criterion(c_id, "C1", "Part 1", 8.0, "volatile")
        self.assertEqual(database.get_criteria_with_ids(q_id)[0][3], 8.0)
        database.delete_criterion(c_id)
        self.assertEqual(database.get_criteria(q_id), [])

    def test_submission_validation_and_duplicates(self):
        _, q_id = self._seed_exam_question_criterion()
        with self.assertRaises(ValueError):
            database.submit_student_answer(q_id, "", "Answer")
        with self.assertRaises(ValueError):
            database.submit_student_answer(9999, "STU01", "Answer")

        sub_id = database.submit_student_answer(q_id, "STU01", "First answer")
        with self.assertRaises(ValueError):
            database.submit_student_answer(q_id, "stu01", "Duplicate")

        resub_id = database.submit_student_answer(q_id, "STU01", "Updated answer", allow_resubmit=True)
        self.assertEqual(sub_id, resub_id)

    def test_collaborative_approval_workflow_and_manual_marks(self):
        exam_id, q_id = self._seed_exam_question_criterion(mode="Collaborative", approvals=2)
        sub_id = database.submit_student_answer(q_id, "STU01", "RAM is volatile.")

        sample_result = [{
            "criterion": "Definition",
            "max_marks": 10.0,
            "similarity": 0.72,
            "suggested_marks": 7.0,
            "evidence": "RAM is volatile.",
            "review_required": False,
        }]

        # Blocked before collaborative rubric approvals complete
        with self.assertRaises(ValueError):
            database.save_assessment(sub_id, sample_result)

        database.submit_rubric_review(exam_id, "Alice", "Approved")
        # Duplicate review by same teacher (different case) does not count twice
        database.submit_rubric_review(exam_id, "alice", "Approved")
        status = database.get_rubric_approval_status(exam_id)
        self.assertEqual(status["approved_count"], 1)
        self.assertEqual(status["status"], "Pending")

        database.submit_rubric_review(exam_id, "Bob", "Approved")
        self.assertEqual(database.get_rubric_approval_status(exam_id)["status"], "Approved")

        run_id = database.save_assessment(sub_id, sample_result)
        database.update_criterion_marks(run_id, "Definition", 9.0)

        with self.assertRaises(ValueError):
            database.finalize_assessment(run_id, "Ok", reviewer_name="")

        final_total = database.finalize_assessment(run_id, "Well done", reviewer_name="Dr. Smith")
        self.assertEqual(final_total, 9.0)

        # Approved assessments cannot be modified or reassessed
        with self.assertRaises(ValueError):
            database.update_criterion_marks(run_id, "Definition", 5.0)
        with self.assertRaises(ValueError):
            database.finalize_assessment(run_id, "Again")
        with self.assertRaises(ValueError):
            database.save_assessment(sub_id, sample_result)

    def test_analytics_empty_and_multi_run(self):
        empty = get_institutional_analytics()
        self.assertEqual(empty["summary"]["total_exams"], 0)
        self.assertEqual(empty["summary"]["avg_score_pct"], 0.0)
        self.assertIn("score_pct", empty["approved_scores_df"].columns)

        _, q_id = self._seed_exam_question_criterion()
        sub_id = database.submit_student_answer(q_id, "STU01", "RAM is volatile.")
        run1 = database.save_assessment(sub_id, [{
            "criterion": "Definition", "max_marks": 10.0, "similarity": 0.6,
            "suggested_marks": 6.0, "evidence": "RAM is volatile.", "review_required": False,
        }])
        run2 = database.save_assessment(sub_id, [{
            "criterion": "Definition", "max_marks": 10.0, "similarity": 0.7,
            "suggested_marks": 7.0, "evidence": "RAM is volatile.", "review_required": False,
        }])
        database.update_criterion_marks(run2, "Definition", 8.0)
        database.finalize_assessment(run2, "Good")

        analytics = get_institutional_analytics()
        self.assertEqual(analytics["summary"]["total_submissions"], 1)
        self.assertEqual(analytics["summary"]["total_assessments"], 2)
        self.assertEqual(analytics["summary"]["approved_assessments"], 1)
        self.assertEqual(analytics["summary"]["pending_reviews"], 1)
        self.assertEqual(analytics["summary"]["avg_score_pct"], 80.0)
        self.assertEqual(analytics["summary"]["avg_ai_teacher_delta"], 1.0)
        self.assertEqual(int(analytics["exam_summary_df"].iloc[0]["submissions"]), 1)


if __name__ == "__main__":
    unittest.main()
