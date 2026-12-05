
import streamlit as st
from modules.ai_assessment import assess_answer
from database import (
    initialize_database,
    create_exam,
    get_all_exams,
    get_exam_count,
    get_exams_for_dropdown,
    create_question,
    get_questions_for_exam,
    create_criterion,
    get_criteria,
    add_reference_answer,
    get_reference_answers,
    create_submission_table,
    submit_student_answer,
    get_student_answers,
    create_assessment_tables,
    save_assessment,
    get_assessments,
    get_assessment_details,
    update_criterion_marks,
    finalize_assessment,
    get_assessment_history_details
)

# Initialize database
initialize_database()
from database import create_rubric_tables
from database import create_submission_table
from database import create_assessment_tables
create_rubric_tables()
create_submission_table()
create_assessment_tables()
# Page configuration
st.set_page_config(
    page_title="GradeMind",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 GradeMind")
st.subheader("AI-Powered Institutional Assessment Platform")

st.write(
    "A smarter way to evaluate student answer sheets "
    "using standardized marking rubrics."
)

st.divider()

# Sidebar navigation
st.sidebar.title("GradeMind Menu")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Create Exam",
        "Rubric Builder",
        "Answer Submission",
        "AI Assessment",
        "Teacher Review",
        "Assessment History",
        "Analytics",
    ]
)

# Dashboard
if page == "Dashboard":

    st.header("Dashboard")

    total_exams = get_exam_count()

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Exams", total_exams)
    col2.metric("Assessments", 0)
    col3.metric("Pending Reviews", 0)

    st.info("Welcome to GradeMind!")

    st.subheader("Recent Exams")

    exams = get_all_exams()

    if exams:
        for exam in exams:
            st.write(
                f"**{exam[1]}** | {exam[2]} | "
                f"{exam[3]} | {exam[5]} Marks"
            )
    else:
        st.write("No exams created yet.")

# Create Exam
elif page == "Create Exam":

    st.header("Create New Exam")

    with st.form("exam_form"):

        exam_name = st.text_input("Exam Name")
        subject = st.text_input("Subject")
        class_name = st.text_input("Class / Semester")

        assessment_mode = st.selectbox(
            "Assessment Mode",
            ["Individual", "Collaborative"]
        )

        total_marks = st.number_input(
            "Total Marks",
            min_value=1,
            max_value=500,
            value=100
        )

        submitted = st.form_submit_button("Create Exam")

        if submitted:

            if exam_name.strip() and subject.strip() and class_name.strip():

                create_exam(
                    exam_name,
                    subject,
                    class_name,
                    assessment_mode,
                    total_marks
                )

                st.success("Exam saved successfully!")

            else:
                st.error("Please fill in all required fields.")

# Rubric Builder

elif page == "Rubric Builder":

    st.header("📋 Rubric Builder")

    exams = get_exams_for_dropdown()

    if not exams:
        st.warning("Please create an exam first.")

    else:

        exam_options = {
            exam[1]: exam[0] for exam in exams
        }

        selected_exam = st.selectbox(
            "Select Examination",
            list(exam_options.keys())
        )

        exam_id = exam_options[selected_exam]

        st.divider()

        # ADD QUESTION
        st.subheader("1. Add Question")

        with st.form("question_form"):

            question_number = st.number_input(
                "Question Number",
                min_value=1,
                step=1
            )

            question_text = st.text_area(
                "Question Description"
            )

            question_marks = st.number_input(
                "Maximum Marks",
                min_value=1.0,
                value=10.0
            )

            question_submit = st.form_submit_button(
                "Save Question"
            )

            if question_submit:

                if question_text.strip():

                    create_question(
                        exam_id,
                        question_number,
                        question_text,
                        question_marks
                    )

                    st.success("Question saved!")

                    st.rerun()

                else:
                    st.error("Please enter a question.")

        st.divider()

        # SELECT QUESTION
        questions = get_questions_for_exam(exam_id)

        if questions:

            question_options = {
                f"Q{q[1]}: {q[2][:60]}": q[0]
                for q in questions
            }

            selected_question = st.selectbox(
                "Select Question to Build Its Rubric",
                list(question_options.keys())
            )

            question_id = question_options[selected_question]

            current_question = next(
                q for q in questions if q[0] == question_id
            )

            max_question_marks = current_question[3]

            st.caption(
                f"Question maximum marks: {max_question_marks}"
            )

            st.divider()

            # ADD CRITERIA
            st.subheader("2. Define Marking Criteria")

            with st.form("criteria_form"):

                criterion_name = st.text_input(
                    "Criterion Name"
                )

                description = st.text_area(
                    "What should the student demonstrate?"
                )

                criterion_marks = st.number_input(
                    "Marks for this criterion",
                    min_value=0.5,
                    max_value=float(max_question_marks),
                    value=2.0
                )

                keywords = st.text_input(
                    "Important concepts (comma separated)"
                )

                misconceptions = st.text_area(
                    "Common misconceptions (comma separated)",
                    placeholder="Example: RAM is non-volatile, RAM stores data permanently"
                )

                criteria_submit = st.form_submit_button(
                    "Add Criterion"
                )

                if criteria_submit:

                    existing = get_criteria(question_id)

                    allocated = sum(
                        c[2] for c in existing
                    )

                    if not criterion_name.strip():
                        st.error("Enter a criterion name.")

                    elif allocated + criterion_marks > max_question_marks:
                        st.error(
                            "Allocated marks cannot exceed "
                            "the question's maximum marks."
                        )

                    else:

                        create_criterion(
                            question_id,
                            criterion_name,
                            description,
                            criterion_marks,
                            keywords,
                            misconceptions
                        )

                        st.success("Criterion added!")

                        st.rerun()

            # DISPLAY CRITERIA
            st.divider()

            st.subheader("3. Current Marking Rubric")

            criteria = get_criteria(question_id)

            if criteria:

                total_allocated = 0

                for criterion in criteria:

                    st.write(
                        f"**{criterion[0]}** — "
                        f"{criterion[2]} marks"
                    )

                    st.write(criterion[1])

                    if criterion[3]:
                        st.caption(
                            f"Concepts: {criterion[3]}"
                        )

                    if criterion[4]:
                        st.warning(
                            f"Common misconceptions: {criterion[4]}"
                        )

                    total_allocated += criterion[2]

                st.metric(
                    "Total Marks Allocated",
                    f"{total_allocated} / {max_question_marks}"
                )

            else:
                st.info("No criteria added yet.")

            st.divider()

            # REFERENCE ANSWERS
            st.subheader("4. Add Reference Answers")

            with st.form("reference_form"):

                reference_answer = st.text_area(
                    "Teacher-approved reference answer"
                )

                reference_submit = st.form_submit_button(
                    "Save Reference Answer"
                )

                if reference_submit:

                    if reference_answer.strip():

                        add_reference_answer(
                            question_id,
                            reference_answer
                        )

                        st.success("Reference answer saved!")

                        st.rerun()

                    else:
                        st.error("Enter a reference answer.")

            references = get_reference_answers(question_id)

            st.write(
                f"Saved reference answers: {len(references)}"
            )

            for index, answer in enumerate(references, 1):
                st.write(f"**Reference {index}:** {answer[0]}")

        else:
            st.info("Create your first question to get started.")


elif page == "Answer Submission":

    st.header("📝 Student Answer Submission")

    exams = get_exams_for_dropdown()

    if not exams:
        st.warning("Create an exam first.")

    else:

        exam_options = {
            exam[1]: exam[0] for exam in exams
        }

        selected_exam = st.selectbox(
            "Select Examination",
            list(exam_options.keys())
        )

        exam_id = exam_options[selected_exam]

        questions = get_questions_for_exam(exam_id)

        if not questions:
            st.warning("Add questions to this exam first.")

        else:

            question_options = {
                f"Q{q[1]}: {q[2][:60]}": q[0]
                for q in questions
            }

            selected_question = st.selectbox(
                "Select Question",
                list(question_options.keys())
            )

            question_id = question_options[selected_question]

            st.divider()

            st.subheader("Submit Student Answer")

            with st.form("student_answer_form"):

                student_id = st.text_input(
                    "Student Identifier",
                    placeholder="Example: BCA001"
                )

                answer_text = st.text_area(
                    "Student's Answer",
                    height=250,
                    placeholder="Enter the student's answer here..."
                )

                submitted = st.form_submit_button(
                    "Submit Answer"
                )

                if submitted:

                    if student_id.strip() and answer_text.strip():

                        submit_student_answer(
                            question_id,
                            student_id.strip(),
                            answer_text.strip()
                        )

                        st.success(
                            "Student answer saved successfully!"
                        )

                        st.rerun()

                    else:
                        st.error(
                            "Enter both student ID and answer."
                        )

            st.divider()

            st.subheader("Submitted Answers")

            answers = get_student_answers(question_id)

            if answers:

                for answer in answers:

                    with st.expander(
                        f"Student: {answer[1]} | {answer[3]}"
                    ):

                        st.write(answer[2])

                        st.caption(
                            f"Submitted: {answer[4]}"
                        )

            else:
                st.info("No student answers submitted yet.")


# AI Assessment
elif page == "AI Assessment":

    st.header("🧠 AI Assessment Engine")

    st.warning(
        "Experimental AI scoring: all suggested marks "
        "must be reviewed by a teacher."
    )

    exams = get_exams_for_dropdown()

    if not exams:

        st.warning("Create an examination first.")

    else:

        exam_options = {
            exam[1]: exam[0] for exam in exams
        }

        selected_exam = st.selectbox(
            "Select Examination",
            list(exam_options.keys()),
            key="ai_exam"
        )

        exam_id = exam_options[selected_exam]

        questions = get_questions_for_exam(exam_id)

        if not questions:

            st.warning("No questions found for this exam.")

        else:

            question_options = {
                f"Q{q[1]}: {q[2][:60]}": q[0]
                for q in questions
            }

            selected_question = st.selectbox(
                "Select Question",
                list(question_options.keys()),
                key="ai_question"
            )

            question_id = question_options[selected_question]

            question = next(
                q for q in questions if q[0] == question_id
            )

            st.write("**Question:**", question[2])
            st.write("**Maximum marks:**", question[3])

            criteria = get_criteria(question_id)

            if not criteria:

                st.warning(
                    "Add marking criteria in the Rubric Builder first."
                )

            else:

                answers = get_student_answers(question_id)

                if not answers:

                    st.info(
                        "No student answers available for this question."
                    )

                else:

                    answer_options = {
                        f"{a[1]} - Submission #{a[0]}": a
                        for a in answers
                    }

                    selected_answer_label = st.selectbox(
                        "Select Student Answer",
                        list(answer_options.keys()),
                        key="ai_answer"
                    )

                    selected_answer = answer_options[
                        selected_answer_label
                    ]

                    st.subheader("Student's Answer")

                    st.write(selected_answer[2])

                    if st.button("Analyse Answer", type="primary"):

                        with st.spinner(
                            "AI is analysing the student's answer..."
                        ):

                            results = assess_answer(
                                selected_answer[2],
                                criteria
                            )
                            run_id = save_assessment(
                                selected_answer[0],
                                results
                            )

                            st.success(
                                f"Assessment saved! Review ID: {run_id}"
                            )

                        st.session_state["ai_results"] = results
                        st.session_state["ai_total"] = sum(
                            r["suggested_marks"] for r in results
                        )
                        st.session_state["ai_student"] = (
                            selected_answer[1]
                        )
                        st.session_state["ai_max_marks"] = sum(
                            r["max_marks"] for r in results
                        )

                    if "ai_results" in st.session_state:

                        results = st.session_state["ai_results"]

                        st.divider()

                        st.subheader("Criterion-wise Assessment")

                        for result in results:

                            st.markdown(
                                f"### {result['criterion']}"
                            )

                            col1, col2 = st.columns(2)

                            col1.metric(
                                "Suggested Marks",
                                f"{result['suggested_marks']} / "
                                f"{result['max_marks']}"
                            )

                            col2.metric(
                                "Semantic Similarity",
                                f"{result['similarity'] * 100:.1f}%"
                            )

                            st.write("**Evidence found in answer:**")
                            st.write(result["evidence"])

                            if result["review_required"]:

                                st.warning(
                                    "Low semantic similarity. "
                                    "Teacher review required."
                                )

                            else:

                                st.info(
                                    "Similarity signal detected. "
                                    "Teacher verification is still required."
                                )

                            st.divider()

                        total = st.session_state["ai_total"]
                        maximum = st.session_state["ai_max_marks"]

                        st.subheader("Provisional Assessment")

                        st.metric(
                            "Total Suggested Marks",
                            f"{total:.2f} / {maximum:.2f}"
                        )

                        st.caption(
                            "These are experimental suggestions, "
                            "not validated final grades."
                        )


elif page == "Teacher Review":

    st.header("👨‍🏫 Teacher Review & Approval")

    assessments = get_assessments("Pending Review")

    if not assessments:

        st.success("No assessments waiting for review!")

    else:

        assessment_options = {
            f"Review #{a[0]} | {a[1]} | Suggested: {a[3]:.2f} marks": a[0]
            for a in assessments
        }

        selected_review = st.selectbox(
            "Select Assessment",
            list(assessment_options.keys())
        )

        run_id = assessment_options[selected_review]

        details, submission = get_assessment_details(run_id)

        if submission:

            student_id, answer_text, question_id, status, total = submission

            st.subheader(f"Student: {student_id}")

            st.write("**Submitted answer:**")
            st.write(answer_text)

            st.divider()

            st.subheader("Review Individual Criteria")

            st.caption(
                "You can change each AI-suggested mark. "
                "The final total will be calculated automatically."
            )

            with st.form(f"review_form_{run_id}"):

                edited_marks = []

                for index, criterion in enumerate(details):

                    name = criterion[0]
                    maximum = float(criterion[1])
                    similarity = float(criterion[2])
                    suggested = float(criterion[3])
                    awarded = criterion[4]
                    evidence = criterion[5]
                    review_required = criterion[6]
                    detected = criterion[7]

                    if awarded is None:
                        awarded = suggested

                    st.markdown(f"### {name}")

                    st.write(
                        f"AI suggestion: {suggested:.2f} / {maximum:.2f}"
                    )

                    st.caption(
                        f"Semantic similarity: {similarity * 100:.1f}%"
                    )

                    st.write("**Evidence:**", evidence)

                    if review_required:
                        st.warning("Please inspect this criterion carefully.")

                    if detected:
                        st.error(
                            f"Potential misconception detected: {detected}"
                        )
                        
                    marks = st.number_input(
                        f"Teacher-awarded marks — {name}",
                        min_value=0.0,
                        max_value=maximum,
                        value=float(awarded),
                        step=0.5,
                        key=f"marks_{run_id}_{index}"
                    )

                    edited_marks.append((name, marks))

                    st.divider()

                feedback = st.text_area(
                    "Teacher's overall feedback (optional)"
                )

                approve = st.form_submit_button(
                    "Approve Final Assessment",
                    type="primary"
                )

                if approve:

                    try:

                        for name, marks in edited_marks:

                            update_criterion_marks(
                                run_id,
                                name,
                                marks
                            )

                        final_total = finalize_assessment(
                            run_id,
                            feedback
                        )

                        st.success(
                            f"Assessment approved! Final marks: "
                            f"{final_total:.2f}"
                        )

                        st.rerun()

                    except ValueError as error:

                        st.error(str(error))

elif page == "Assessment History":

    st.header("📚 Assessment History")

    assessments = get_assessments("Approved")

    if not assessments:
        st.info("No approved assessments available yet.")

    else:

        assessment_options = {
            f"Review #{a[0]} | {a[1]} | Final: {a[5]:.2f} marks": a[0]
            for a in assessments
        }

        selected_label = st.selectbox(
            "Select an assessment",
            list(assessment_options.keys())
        )

        run_id = assessment_options[selected_label]

        assessment, criteria = get_assessment_history_details(run_id)

        if assessment:

            student_id = assessment[0]
            answer_text = assessment[1]
            question_id = assessment[2]
            ai_total = assessment[3]
            final_marks = assessment[4]
            feedback = assessment[5]
            assessed_at = assessment[6]
            reviewed_at = assessment[7]

            st.subheader(f"Student: {student_id}")

            col1, col2 = st.columns(2)

            col1.metric("AI Suggested Marks", f"{ai_total:.2f}")
            col2.metric("Teacher Final Marks", f"{final_marks:.2f}")

            st.caption(f"Question ID: {question_id}")

            st.divider()

            st.subheader("Student Answer")
            st.write(answer_text)

            st.divider()

            st.subheader("Criterion-wise Results")

            for criterion in criteria:

                name = criterion[0]
                maximum = criterion[1]
                suggested = criterion[2]
                awarded = criterion[3]
                evidence = criterion[4]

                st.markdown(f"### {name}")

                col1, col2 = st.columns(2)

                col1.metric(
                    "AI Suggested",
                    f"{suggested:.2f} / {maximum:.2f}"
                )

                col2.metric(
                    "Teacher Awarded",
                    f"{awarded:.2f} / {maximum:.2f}"
                    if awarded is not None
                    else "Not recorded"
                )

                st.caption(f"AI Evidence: {evidence}")

                st.divider()

            st.subheader("Teacher Feedback")

            st.write(feedback if feedback else "No feedback provided.")

            st.caption(f"Assessed: {assessed_at}")
            st.caption(f"Reviewed: {reviewed_at}")
            
# Analytics
elif page == "Analytics":

    st.header("Institutional Analytics")

    st.info(
        "Performance analytics will be implemented here."
    )