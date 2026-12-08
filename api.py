from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import database
from modules.ai_assessment import assess_answer
from modules.analytics import get_institutional_analytics


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.initialize_database()
    database.create_rubric_tables()
    database.create_submission_table()
    database.create_assessment_tables()
    database.create_collaboration_tables()
    yield


app = FastAPI(title="GradeMind API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ExamCreate(BaseModel):
    exam_name: str
    subject: str
    class_name: str
    assessment_mode: str
    total_marks: int
    required_approvals: int = 2


class QuestionCreate(BaseModel):
    question_number: int
    question_text: str
    max_marks: float


class CriterionCreate(BaseModel):
    criterion_name: str
    description: str = ""
    max_marks: float
    keywords: str = ""
    misconceptions: str = ""


class ReferenceAnswerCreate(BaseModel):
    answer_text: str


class SubmissionCreate(BaseModel):
    student_identifier: str
    answer_text: str
    allow_resubmit: bool = False


class RubricReviewCreate(BaseModel):
    teacher_name: str
    decision: str
    comments: str = ""
    change_category: str = "General"


class ChangeRequestResolve(BaseModel):
    resolution_notes: str = ""


class CriterionMarkItem(BaseModel):
    criterion_name: str
    marks: float


class FinalizeAssessmentRequest(BaseModel):
    edited_marks: list[CriterionMarkItem] = []
    feedback: str = ""
    reviewer_name: Optional[str] = None


def _handle_value_error(err: ValueError):
    msg = str(err)
    status = 404 if "not found" in msg.lower() else 400
    raise HTTPException(status_code=status, detail=msg)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/dashboard")
def get_dashboard():
    total_exams = database.get_exam_count()
    total_assessments, pending_reviews = database.get_assessment_counts()
    exams = [
        {
            "id": e[0],
            "exam_name": e[1],
            "subject": e[2],
            "class_name": e[3],
            "assessment_mode": e[4],
            "total_marks": e[5],
            "created_at": e[6],
        }
        for e in database.get_all_exams()
    ]
    return {
        "total_exams": total_exams,
        "total_assessments": total_assessments,
        "pending_reviews": pending_reviews,
        "exams": exams,
    }


@app.get("/api/exams")
def list_exams():
    return [
        {
            "id": e[0],
            "exam_name": e[1],
            "subject": e[2],
            "class_name": e[3],
            "assessment_mode": e[4],
            "total_marks": e[5],
            "created_at": e[6],
        }
        for e in database.get_all_exams()
    ]


@app.post("/api/exams", status_code=201)
def create_exam_route(payload: ExamCreate):
    try:
        exam_id = database.create_exam(
            payload.exam_name,
            payload.subject,
            payload.class_name,
            payload.assessment_mode,
            payload.total_marks,
            payload.required_approvals,
        )
        return {"id": exam_id}
    except ValueError as err:
        _handle_value_error(err)


@app.get("/api/exams/{exam_id}/questions")
def list_questions(exam_id: int):
    return [
        {
            "id": q[0],
            "question_number": q[1],
            "question_text": q[2],
            "max_marks": q[3],
        }
        for q in database.get_questions_for_exam(exam_id)
    ]


@app.post("/api/exams/{exam_id}/questions", status_code=201)
def create_question_route(exam_id: int, payload: QuestionCreate):
    try:
        qid = database.create_question(
            exam_id, payload.question_number, payload.question_text, payload.max_marks
        )
        return {"id": qid}
    except ValueError as err:
        _handle_value_error(err)


@app.put("/api/questions/{question_id}")
def update_question_route(question_id: int, payload: QuestionCreate):
    try:
        database.update_question(
            question_id, payload.question_number, payload.question_text, payload.max_marks
        )
        return {"updated": True}
    except ValueError as err:
        _handle_value_error(err)


@app.get("/api/questions/{question_id}/criteria")
def list_criteria(question_id: int):
    return [
        {
            "id": c[0],
            "criterion_name": c[1],
            "description": c[2] or "",
            "max_marks": c[3],
            "keywords": c[4] or "",
            "misconceptions": c[5] or "",
        }
        for c in database.get_criteria_with_ids(question_id)
    ]


@app.post("/api/questions/{question_id}/criteria", status_code=201)
def create_criterion_route(question_id: int, payload: CriterionCreate):
    try:
        database.create_criterion(
            question_id,
            payload.criterion_name,
            payload.description,
            payload.max_marks,
            payload.keywords,
            payload.misconceptions,
        )
        return {"created": True}
    except ValueError as err:
        _handle_value_error(err)


@app.put("/api/criteria/{criterion_id}")
def update_criterion_route(criterion_id: int, payload: CriterionCreate):
    try:
        database.update_criterion(
            criterion_id,
            payload.criterion_name,
            payload.description,
            payload.max_marks,
            payload.keywords,
            payload.misconceptions,
        )
        return {"updated": True}
    except ValueError as err:
        _handle_value_error(err)


@app.get("/api/questions/{question_id}/references")
def list_references(question_id: int):
    return [
        {"id": r[0], "answer_text": r[1]}
        for r in database.get_reference_answers_with_ids(question_id)
    ]


@app.post("/api/questions/{question_id}/references", status_code=201)
def create_reference_route(question_id: int, payload: ReferenceAnswerCreate):
    try:
        database.add_reference_answer(question_id, payload.answer_text)
        return {"created": True}
    except ValueError as err:
        _handle_value_error(err)


@app.put("/api/references/{reference_id}")
def update_reference_route(reference_id: int, payload: ReferenceAnswerCreate):
    try:
        database.update_reference_answer(reference_id, payload.answer_text)
        return {"updated": True}
    except ValueError as err:
        _handle_value_error(err)


@app.get("/api/exams/{exam_id}/rubric-review")
def get_rubric_review_data(exam_id: int):
    try:
        status = database.get_rubric_approval_status(exam_id)
    except ValueError as err:
        _handle_value_error(err)

    questions = []
    for q in database.get_questions_for_exam(exam_id):
        criteria = [
            {
                "id": c[0],
                "criterion_name": c[1],
                "description": c[2] or "",
                "max_marks": c[3],
                "keywords": c[4] or "",
                "misconceptions": c[5] or "",
            }
            for c in database.get_criteria_with_ids(q[0])
        ]
        questions.append({
            "id": q[0],
            "question_number": q[1],
            "question_text": q[2],
            "max_marks": q[3],
            "criteria": criteria,
        })

    reviews = [
        {
            "teacher_name": r[0],
            "decision": r[1],
            "comments": r[2],
            "change_category": r[3],
            "reviewed_at": r[4],
            "reviewed_version": r[5],
        }
        for r in database.get_rubric_reviews(exam_id)
    ]

    def _map_req(req):
        return {
            "id": req[0],
            "teacher_name": req[1],
            "rubric_version": req[2],
            "category": req[3],
            "comments": req[4],
            "status": req[5],
            "resolution_notes": req[6],
            "created_at": req[7],
        }

    return {
        "status": status,
        "questions": questions,
        "reviews": reviews,
        "open_requests": [_map_req(r) for r in database.get_change_requests(exam_id, "Open")],
        "addressed_requests": [_map_req(r) for r in database.get_change_requests(exam_id, "Addressed")],
    }


@app.post("/api/exams/{exam_id}/rubric-review")
def submit_rubric_review_route(exam_id: int, payload: RubricReviewCreate):
    try:
        database.submit_rubric_review(
            exam_id,
            payload.teacher_name,
            payload.decision,
            payload.comments,
            payload.change_category,
        )
        return {"submitted": True}
    except ValueError as err:
        _handle_value_error(err)


@app.post("/api/change-requests/{request_id}/resolve")
def resolve_change_request_route(request_id: int, payload: ChangeRequestResolve):
    try:
        database.resolve_change_request(request_id, payload.resolution_notes)
        return {"resolved": True}
    except ValueError as err:
        _handle_value_error(err)


@app.get("/api/questions/{question_id}/submissions")
def list_submissions(question_id: int):
    return [
        {
            "id": s[0],
            "student_identifier": s[1],
            "answer_text": s[2],
            "status": s[3],
            "submitted_at": s[4],
        }
        for s in database.get_student_answers(question_id)
    ]


@app.post("/api/questions/{question_id}/submissions", status_code=201)
def create_submission_route(question_id: int, payload: SubmissionCreate):
    try:
        sub_id = database.submit_student_answer(
            question_id,
            payload.student_identifier,
            payload.answer_text,
            allow_resubmit=payload.allow_resubmit,
        )
        return {"id": sub_id}
    except ValueError as err:
        _handle_value_error(err)


@app.post("/api/submissions/{submission_id}/assess")
def run_ai_assessment_route(submission_id: int):
    with database._db_tx() as conn:
        row = conn.execute(
            """
            SELECT sa.question_id, sa.answer_text, q.exam_id
            FROM student_answers sa
            JOIN questions q ON sa.question_id = q.id
            WHERE sa.id = ?
            """,
            (submission_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Submission not found.")
    question_id, answer_text, exam_id = row

    try:
        rubric_status = database.get_rubric_approval_status(exam_id)
        if rubric_status["status"] != "Approved":
            raise ValueError(
                "This examination's rubric has not been approved. Please complete teacher review before AI assessment."
            )
        criteria = database.get_criteria_with_ids(question_id)
        if not criteria:
            raise ValueError("Add marking criteria in the Rubric Builder first.")
        reference_answers = database.get_reference_answers_with_ids(question_id)
        results = assess_answer(answer_text, criteria, reference_answers=reference_answers)
        run_id = database.save_assessment(submission_id, results)
        return {
            "run_id": run_id,
            "total_suggested": round(sum(r["suggested_marks"] for r in results), 2),
            "total_max": round(sum(r["max_marks"] for r in results), 2),
            "results": results,
        }
    except ValueError as err:
        _handle_value_error(err)


@app.get("/api/assessments")
def list_assessments(status: Optional[str] = None):
    return [
        {
            "run_id": a[0],
            "student_identifier": a[1],
            "question_id": a[2],
            "total_suggested_marks": a[3],
            "status": a[4],
            "final_marks": a[5],
            "assessed_at": a[6],
        }
        for a in database.get_assessments(status=status)
    ]


@app.get("/api/assessments/{run_id}")
def get_assessment_detail_route(run_id: int):
    details, submission = database.get_assessment_details(run_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Assessment run not found.")

    def _split_csv(val):
        return [item.strip() for item in (val or "").split(",") if item.strip()]

    return {
        "run_id": run_id,
        "submission": {
            "student_identifier": submission[0],
            "answer_text": submission[1],
            "question_id": submission[2],
            "status": submission[3],
            "total_suggested_marks": submission[4],
        },
        "criteria": [
            {
                "criterion_name": c[0],
                "max_marks": c[1],
                "similarity": c[2],
                "suggested_marks": c[3],
                "awarded_marks": c[4],
                "evidence": c[5],
                "review_required": bool(c[6]),
                "detected_misconceptions": c[7] or "",
                "matched_keywords": _split_csv(c[8]),
                "partially_matched_keywords": _split_csv(c[9]),
                "missing_keywords": _split_csv(c[10]),
                "reference_coverage": c[11],
                "reference_consensus_coverage": c[12],
                "reference_unique_coverage": c[13],
            }
            for c in details
        ],
    }


@app.post("/api/assessments/{run_id}/finalize")
def finalize_assessment_route(run_id: int, payload: FinalizeAssessmentRequest):
    try:
        for item in payload.edited_marks:
            database.update_criterion_marks(run_id, item.criterion_name, item.marks)
        final_total = database.finalize_assessment(
            run_id, feedback=payload.feedback, reviewer_name=payload.reviewer_name
        )
        return {"final_marks": final_total, "status": "Approved"}
    except ValueError as err:
        _handle_value_error(err)


@app.get("/api/assessments/{run_id}/history")
def get_assessment_history_route(run_id: int):
    assessment, criteria = database.get_assessment_history_details(run_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment history not found.")
    return {
        "run_id": run_id,
        "student_identifier": assessment[0],
        "answer_text": assessment[1],
        "question_id": assessment[2],
        "ai_total": assessment[3],
        "final_marks": assessment[4],
        "feedback": assessment[5] or "",
        "assessed_at": assessment[6],
        "reviewed_at": assessment[7],
        "criteria": [
            {
                "criterion_name": c[0],
                "max_marks": c[1],
                "suggested_marks": c[2],
                "awarded_marks": c[3],
                "evidence": c[4],
                "reference_coverage": c[5],
                "reference_consensus_coverage": c[6],
                "reference_unique_coverage": c[7],
            }
            for c in criteria
        ],
    }


@app.get("/api/analytics")
def get_analytics_route():
    data = get_institutional_analytics()
    return {
        "summary": data["summary"],
        "exam_summary": data["exam_summary_df"].fillna(0).to_dict(orient="records"),
        "approved_scores": data["approved_scores_df"].fillna(0).to_dict(orient="records"),
        "criterion_stats": data["criterion_df"].fillna(0).to_dict(orient="records"),
    }
