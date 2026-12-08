import pandas as pd
from database import get_connection


def get_institutional_analytics():
    """Aggregate exam, submission, assessment, and criterion metrics from SQLite."""
    connection = get_connection()
    try:
        summary_row = connection.execute("""
            SELECT
                (SELECT COUNT(*) FROM exams),
                (SELECT COUNT(*) FROM student_answers),
                (SELECT COUNT(*) FROM assessment_runs),
                (SELECT COUNT(*) FROM assessment_runs WHERE status = 'Approved'),
                (SELECT COUNT(*) FROM assessment_runs WHERE status = 'Pending Review')
        """).fetchone()

        scores_df = pd.read_sql_query("""
            SELECT
                e.exam_name,
                e.subject,
                q.question_number,
                q.max_marks,
                sa.student_identifier,
                ar.total_suggested_marks AS ai_suggested,
                ar.final_marks,
                ar.status
            FROM assessment_runs ar
            JOIN student_answers sa ON ar.submission_id = sa.id
            JOIN questions q ON sa.question_id = q.id
            JOIN exams e ON q.exam_id = e.id
            ORDER BY ar.id DESC
        """, connection)

        exam_df = pd.read_sql_query("""
            SELECT
                e.exam_name,
                e.subject,
                COUNT(DISTINCT sa.id) AS submissions,
                COUNT(DISTINCT CASE WHEN ar.status = 'Approved' THEN ar.id END) AS approved,
                COUNT(DISTINCT CASE WHEN ar.status = 'Pending Review' THEN ar.id END) AS pending,
                ROUND(AVG(CASE WHEN ar.status = 'Approved' THEN ar.final_marks END), 2) AS avg_final_marks,
                ROUND(AVG(ar.total_suggested_marks), 2) AS avg_ai_marks
            FROM exams e
            LEFT JOIN questions q ON q.exam_id = e.id
            LEFT JOIN student_answers sa ON sa.question_id = q.id
            LEFT JOIN assessment_runs ar ON ar.submission_id = sa.id
            GROUP BY e.id, e.exam_name, e.subject
            ORDER BY e.id DESC
        """, connection)

        criterion_df = pd.read_sql_query("""
            SELECT
                cr.criterion_name,
                COUNT(*) AS evaluations,
                ROUND(AVG(cr.similarity) * 100, 1) AS avg_similarity_pct,
                ROUND(AVG(cr.review_required) * 100, 1) AS review_flag_pct,
                ROUND(AVG(CASE WHEN cr.max_marks > 0 THEN COALESCE(cr.awarded_marks, cr.suggested_marks) / cr.max_marks END) * 100, 1) AS avg_score_pct
            FROM criterion_results cr
            GROUP BY cr.criterion_name
            ORDER BY evaluations DESC
        """, connection)
    finally:
        connection.close()

    approved_df = scores_df[scores_df["status"] == "Approved"].copy() if not scores_df.empty else scores_df.copy()
    if not approved_df.empty:
        valid_max = approved_df["max_marks"].where(approved_df["max_marks"] > 0)
        approved_df["score_pct"] = (approved_df["final_marks"] / valid_max * 100).round(2)
        approved_df["ai_teacher_delta"] = (approved_df["final_marks"] - approved_df["ai_suggested"]).round(2)
        valid_pct = approved_df["score_pct"].dropna()
        valid_delta = approved_df["ai_teacher_delta"].dropna()
        avg_score_pct = float(valid_pct.mean()) if not valid_pct.empty else 0.0
        avg_delta = float(valid_delta.mean()) if not valid_delta.empty else 0.0
    else:
        approved_df["score_pct"] = pd.Series(dtype="float64")
        approved_df["ai_teacher_delta"] = pd.Series(dtype="float64")
        avg_score_pct = 0.0
        avg_delta = 0.0

    return {
        "summary": {
            "total_exams": summary_row[0],
            "total_submissions": summary_row[1],
            "total_assessments": summary_row[2],
            "approved_assessments": summary_row[3],
            "pending_reviews": summary_row[4],
            "avg_score_pct": round(avg_score_pct, 1),
            "avg_ai_teacher_delta": round(avg_delta, 2),
        },
        "exam_summary_df": exam_df,
        "approved_scores_df": approved_df,
        "criterion_df": criterion_df,
    }
