
import streamlit as st
import plotly.express as px
from modules.ai_assessment import assess_answer
from modules.analytics import get_institutional_analytics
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
    resolve_change_request,
    submit_student_answer,
    get_student_answers,
    create_assessment_tables,
    save_assessment,
    get_assessments,
    get_assessment_counts,
    get_assessment_details,
    update_criterion_marks,
    finalize_assessment,
    get_assessment_history_details,
    create_collaboration_tables,
    submit_rubric_review,
    get_rubric_reviews,
    get_rubric_approval_status,
    update_criterion,
    get_criteria_with_ids,
    update_question,
    get_reference_answers_with_ids,
    update_reference_answer,
    get_change_requests
)

# Initialize database
initialize_database()
from database import create_rubric_tables
from database import create_submission_table
from database import create_assessment_tables
from database import create_collaboration_tables
create_rubric_tables()
create_submission_table()
create_assessment_tables()
create_collaboration_tables()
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
        "Rubric Review",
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
    total_assessments, pending_reviews = get_assessment_counts()

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Exams", total_exams)
    col2.metric("Assessments", total_assessments)
    col3.metric("Pending Reviews", pending_reviews)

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

        if assessment_mode == "Collaborative":
            required_approvals = st.number_input(
                "Required teacher approvals",
                min_value=2,
                max_value=20,
                value=2,
                step=1
            )
        else:
            required_approvals = 1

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
                    total_marks,
                    required_approvals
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
            list(exam_options.keys()),
            key="rubric_exam"
        )

        exam_id = exam_options[selected_exam]

        st.divider()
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
                value=10.0,
                step=0.5
            )

            question_submit = st.form_submit_button(
                "Save Question"
            )

            if question_submit:
                if question_text.strip():
                    create_question(
                        exam_id,
                        question_number,
                        question_text.strip(),
                        question_marks
                    )

                    st.success("Question saved!")
                    st.rerun()
                else:
                    st.error("Please enter a question.")

        st.divider()
        st.subheader("2. Select Question")

        questions = get_questions_for_exam(exam_id)

        if not questions:
            st.warning(
                "Add your first question to start building its rubric."
            )
            st.stop()

        question_options = {
            f"Q{q[1]}: {q[2][:60]}": q[0]
            for q in questions
        }

        selected_question_label = st.selectbox(
            "Select Question to Build Its Rubric",
            list(question_options.keys()),
            key="rubric_question"
        )

        question_id = question_options[selected_question_label]

        selected_question_data = next(
            q for q in questions if q[0] == question_id
        )

        # Get actual question data from the database record.
        raw_max_marks = selected_question_data[3]

        try:
            max_question_marks = float(raw_max_marks)
            if max_question_marks <= 0:
                max_question_marks = 1.0
        except (TypeError, ValueError):
            max_question_marks = 1.0
            st.warning(
                "This question has an invalid maximum-marks value. "
                "The edit form will use 1.0 as a temporary fallback."
            )

        st.divider()
        st.subheader("3. Edit Existing Question")

        with st.form("edit_question_form"):
            new_question_number = st.number_input(
                "Question number",
                min_value=1,
                value=int(selected_question_data[1]),
                step=1
            )

            new_question_text = st.text_area(
                "Question text",
                value=selected_question_data[2] or ""
            )

            new_question_marks = st.number_input(
                "Question maximum marks",
                min_value=1.0,
                value=max_question_marks,
                step=0.5
            )

            update_question_submit = st.form_submit_button(
                "Update Question"
            )

            if update_question_submit:
                if not new_question_text.strip():
                    st.error("Question text is required.")
                else:
                    try:
                        update_question(
                            question_id,
                            new_question_number,
                            new_question_text.strip(),
                            new_question_marks
                        )

                        st.success("Question updated successfully!")
                        st.rerun()

                    except Exception as error:
                        st.error(
                            f"Unable to update question: {error}"
                        )

        st.divider()
        st.subheader("4. Define Marking Criteria")

        existing = get_criteria(question_id)

        allocated = sum(float(c[2]) for c in existing)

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
                max_value=max_question_marks,
                value=min(2.0, max_question_marks),
                step=0.5
            )

            keywords = st.text_input(
                "Important concepts (comma separated)"
            )

            misconceptions = st.text_area(
                "Common misconceptions (comma separated)",
                placeholder=(
                    "Example: RAM is non-volatile, "
                    "RAM stores data permanently"
                )
            )

            criteria_submit = st.form_submit_button(
                "Add Criterion"
            )

            if criteria_submit:
                if not criterion_name.strip():
                    st.error("Enter a criterion name.")

                elif allocated + criterion_marks > max_question_marks:
                    st.error(
                        "Allocated marks cannot exceed "
                        "the question's maximum marks."
                    )

                else:
                    try:
                        create_criterion(
                            question_id,
                            criterion_name.strip(),
                            description,
                            criterion_marks,
                            keywords,
                            misconceptions
                        )

                        st.success("Criterion added!")
                        st.rerun()

                    except Exception as error:
                        st.error(
                            f"Unable to add criterion: {error}"
                        )

        st.divider()
        st.subheader("5. Edit Existing Criteria")

        existing_criteria = get_criteria_with_ids(question_id)

        if existing_criteria:
            criterion_options = {
                f"{item[1]} ({item[3]} marks)": item
                for item in existing_criteria
            }

            selected_label = st.selectbox(
                "Select criterion to edit",
                list(criterion_options.keys()),
                key="edit_criterion_select"
            )

            selected = criterion_options[selected_label]

            with st.form("edit_criterion_form"):
                new_name = st.text_input(
                    "Criterion name",
                    value=selected[1]
                )

                new_description = st.text_area(
                    "Description",
                    value=selected[2] or ""
                )

                new_marks = st.number_input(
                    "Maximum marks",
                    min_value=0.5,
                    max_value=max_question_marks,
                    value=float(selected[3]),
                    step=0.5
                )

                new_keywords = st.text_area(
                    "Keywords",
                    value=selected[4] or ""
                )

                new_misconceptions = st.text_area(
                    "Common misconceptions",
                    value=selected[5] or ""
                )

                save_changes = st.form_submit_button(
                    "Save Rubric Changes"
                )

                if save_changes:
                    if not new_name.strip():
                        st.error("Criterion name is required.")

                    else:
                        try:
                            other_allocated = sum(
                                float(item[3])
                                for item in existing_criteria
                                if item[0] != selected[0]
                            )

                            if (
                                other_allocated + new_marks
                                > max_question_marks
                            ):
                                st.error(
                                    "Updated criteria marks exceed "
                                    "the question's maximum marks."
                                )
                            else:
                                update_criterion(
                                    selected[0],
                                    new_name.strip(),
                                    new_description,
                                    new_marks,
                                    new_keywords,
                                    new_misconceptions
                                )

                                st.success(
                                    "Criterion updated successfully!"
                                )
                                st.rerun()

                        except Exception as error:
                            st.error(
                                f"Unable to update criterion: {error}"
                            )
        else:
            st.info("No criteria available to edit.")

        st.divider()
        st.subheader("6. Current Marking Rubric")

        criteria = get_criteria(question_id)

        if criteria:
            total_allocated = 0.0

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

                total_allocated += float(criterion[2])

            st.metric(
                "Total Marks Allocated",
                f"{total_allocated} / {max_question_marks}"
            )

        else:
            st.info("No criteria added yet.")

        st.divider()
        st.subheader("7. Reference Answers")

        reference_answers = get_reference_answers_with_ids(
            question_id
        )

        if reference_answers:
            answer_options = {
                f"Reference Answer {answer[0]}": answer
                for answer in reference_answers
            }

            selected_answer_label = st.selectbox(
                "Select reference answer to edit",
                list(answer_options.keys()),
                key="edit_reference_select"
            )

            selected_answer = answer_options[selected_answer_label]

            with st.form("edit_reference_answer_form"):
                updated_answer = st.text_area(
                    "Reference answer",
                    value=selected_answer[1]
                )

                update_reference_submit = st.form_submit_button(
                    "Update Reference Answer"
                )

                if update_reference_submit:
                    if not updated_answer.strip():
                        st.error("Reference answer cannot be empty.")
                    else:
                        try:
                            update_reference_answer(
                                selected_answer[0],
                                updated_answer.strip()
                            )

                            st.success("Reference answer updated!")
                            st.rerun()

                        except Exception as error:
                            st.error(
                                f"Unable to update answer: {error}"
                            )
        else:
            st.info("No reference answers available yet.")

        with st.form("reference_form"):
            reference_answer = st.text_area(
                "Add teacher-approved reference answer"
            )

            reference_submit = st.form_submit_button(
                "Save Reference Answer"
            )

            if reference_submit:
                if reference_answer.strip():
                    try:
                        add_reference_answer(
                            question_id,
                            reference_answer.strip()
                        )

                        st.success("Reference answer saved!")
                        st.rerun()

                    except Exception as error:
                        st.error(
                            f"Unable to save reference answer: {error}"
                        )
                else:
                    st.error("Enter a reference answer.")

        references = get_reference_answers(question_id)

        st.write(
            f"Saved reference answers: {len(references)}"
        )

        for index, answer in enumerate(references, 1):
            st.write(f"**Reference {index}:** {answer[0]}")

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
                        try:
                            submit_student_answer(
                                question_id,
                                student_id.strip(),
                                answer_text.strip()
                            )

                            st.success(
                                "Student answer saved successfully!"
                            )

                            st.rerun()
                        except ValueError as error:
                            st.error(str(error))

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

                    submission_id = selected_answer[0]

                    st.subheader("Student's Answer")
                    st.write(selected_answer[2])

                    if st.button("Analyse Answer"):

                        rubric_status = get_rubric_approval_status(exam_id)

                        if rubric_status["status"] != "Approved":
                            st.error(
                                "This examination's rubric has not been approved. "
                                "Please complete teacher review before AI assessment."
                            )
                            
                        else:
                            try:
                                reference_answers = get_reference_answers_with_ids(question_id)
                                criteria_with_ids = get_criteria_with_ids(question_id)

                                results = assess_answer(
                                    selected_answer[2],
                                    criteria_with_ids,
                                    reference_answers=reference_answers
                                )

                                run_id = save_assessment(
                                    submission_id,
                                    results
                                )

                                st.session_state["ai_results"] = results
                                st.session_state["ai_total"] = sum(
                                    r["suggested_marks"] for r in results
                                )
                                st.session_state["ai_max_marks"] = sum(
                                    r["max_marks"] for r in results
                                )
                                st.session_state["ai_student"] = (
                                    selected_answer[1]
                                )
                                st.session_state["ai_submission_id"] = (
                                    submission_id
                                )
                                st.session_state["ai_run_id"] = run_id

                                st.success(
                                    f"Assessment saved! Review ID: {run_id}"
                                )
                            except Exception as error:
                                st.error(
                                    f"Unable to assess answer: {error}"
                                )
                    
                    # Display results only for the selected submission
                    if (
                        "ai_results" in st.session_state
                        and st.session_state.get("ai_submission_id")
                        == submission_id
                    ):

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
                                f"{result['suggested_marks']:.2f} / "
                                f"{result['max_marks']:.2f}"
                            )

                            col2.metric(
                                "Semantic Similarity",
                                f"{result['similarity'] * 100:.1f}%"
                            )

                            st.divider()

                            # Concept coverage
                            st.markdown("**Concept Analysis**")

                            matched = result.get(
                                "matched_keywords", []
                            )

                            partial = result.get(
                                "partially_matched_keywords", []
                            )

                            missing = result.get(
                                "missing_keywords", []
                            )

                            concept_col1, concept_col2 = st.columns(2)

                            with concept_col1:

                                st.markdown("**Matched concepts**")

                                if matched:
                                    for item in matched:
                                        st.success(f"✓ {item}")
                                else:
                                    st.info("No matched concepts.")

                                st.markdown("**Partially matched**")

                                if partial:
                                    for item in partial:
                                        st.warning(f"◐ {item}")
                                else:
                                    st.caption("None detected.")

                            with concept_col2:

                                st.markdown("**Missing concepts**")

                                if missing:
                                    for item in missing:
                                        st.error(f"✗ {item}")
                                else:
                                    st.success("No missing concepts.")

                            coverage = result.get(
                                "concept_coverage"
                            )

                            if coverage is not None:

                                st.write(
                                    f"Concept coverage: "
                                    f"{coverage * 100:.1f}%"
                                )

                                st.progress(
                                    max(0.0, min(1.0, coverage))
                                )

                                # Reference Answer Analysis
                                st.markdown("**Reference Answer Analysis**")

                                reference_coverage = result.get("reference_coverage")
                                consensus_coverage = result.get("reference_consensus_coverage")
                                unique_coverage = result.get("reference_unique_coverage")

                                if reference_coverage is not None:

                                    ref_col1, ref_col2, ref_col3 = st.columns(3)

                                    ref_col1.metric(
                                        "Overall Reference Coverage",
                                        f"{reference_coverage * 100:.1f}%"
                                    )

                                    ref_col2.metric(
                                        "Consensus Coverage",
                                        f"{consensus_coverage * 100:.1f}%"
                                        if consensus_coverage is not None else "N/A"
                                    )

                                    ref_col3.metric(
                                        "Unique Coverage",
                                        f"{unique_coverage * 100:.1f}%"
                                        if unique_coverage is not None else "N/A"
                                    )

                                    st.caption(
                                        "These experimental scores estimate how closely the student's "
                                        "answer covers concepts found across the teacher reference answers."
                                    )

                                else:
                                    st.info(
                                        "No relevant reference-answer coverage could be calculated "
                                        "for this criterion."
                                    )
                                st.divider()

                            # Misconception detection
                            detected = result.get(
                                "detected_misconceptions", []
                            )

                            st.markdown("**Misconception Analysis**")

                            if detected:

                                for misconception in detected:
                                    st.error(
                                        f"Potential misconception: "
                                        f"{misconception}"
                                    )

                            else:

                                st.success(
                                    "No configured misconception "
                                    "phrases detected."
                                )

                            # Evidence
                            st.markdown("**Supporting Evidence**")

                            st.info(result["evidence"])

                            if result["review_required"]:

                                st.warning(
                                    "Teacher review required. "
                                    "One or more assessment signals "
                                    "need attention."
                                )

                            else:

                                st.info(
                                    "No automatic review flag. "
                                    "Teacher verification is still required."
                                )

                            st.divider()

                        # Overall result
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

                    matched = [
                        item.strip() for item in (criterion[8] or "").split(",")
                        if item.strip()
                    ]

                    partial = [
                        item.strip() for item in (criterion[9] or "").split(",")
                        if item.strip()
                    ]

                    missing = [
                        item.strip() for item in (criterion[10] or "").split(",")
                        if item.strip()
                    ]

                    reference_coverage = criterion[11]

                    consensus_coverage = criterion[12]

                    unique_coverage = criterion[13]
                    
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

                    if matched:
                        st.success("Matched concepts: " + ", ".join(matched))

                    if partial:
                        st.warning("Partially understood: " + ", ".join(partial))

                    if missing:
                        st.error("Missing concepts: " + ", ".join(missing))
                        
                    if reference_coverage is not None:
                        st.markdown("**Reference Answer Analysis**")

                        ref_col1, ref_col2, ref_col3 = st.columns(3)

                        ref_col1.metric(
                            "Overall Reference Coverage",
                            f"{reference_coverage * 100:.1f}%"
                        )

                        ref_col2.metric(
                            "Consensus Coverage",
                            f"{consensus_coverage * 100:.1f}%"
                            if consensus_coverage is not None else "N/A"
                        )

                        ref_col3.metric(
                            "Unique Coverage",
                            f"{unique_coverage * 100:.1f}%"
                            if unique_coverage is not None else "N/A"
                        )

                        st.caption(
                            "Experimental estimates based on the saved teacher reference answers."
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
            f"Review #{a[0]} | {a[1]} | Final: {(a[5] or 0.0):.2f} marks": a[0]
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
                reference_coverage = criterion[5]
                consensus_coverage = criterion[6]
                unique_coverage = criterion[7]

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

                if reference_coverage is not None:
                    st.markdown("**Reference Answer Analysis**")

                    ref_col1, ref_col2, ref_col3 = st.columns(3)

                    ref_col1.metric(
                        "Overall Reference Coverage",
                        f"{reference_coverage * 100:.1f}%"
                    )

                    ref_col2.metric(
                        "Consensus Coverage",
                        f"{consensus_coverage * 100:.1f}%"
                        if consensus_coverage is not None else "N/A"
                    )

                    ref_col3.metric(
                        "Unique Coverage",
                        f"{unique_coverage * 100:.1f}%"
                        if unique_coverage is not None else "N/A"
                    )
                st.divider()

            st.subheader("Teacher Feedback")

            st.write(feedback if feedback else "No feedback provided.")

            st.caption(f"Assessed: {assessed_at}")
            st.caption(f"Reviewed: {reviewed_at}")
            
# Analytics
elif page == "Analytics":

    st.header("Institutional Analytics")

    analytics = get_institutional_analytics()
    summary = analytics["summary"]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Exams", summary["total_exams"])
    col2.metric("Student Submissions", summary["total_submissions"])
    col3.metric("Approved Assessments", summary["approved_assessments"])
    col4.metric("Average Score", f"{summary['avg_score_pct']:.1f}%")

    st.caption(
        f"Pending reviews: {summary['pending_reviews']} | "
        f"Avg Teacher - AI delta: {summary['avg_ai_teacher_delta']:+.2f} marks"
    )

    st.divider()
    st.subheader("Exam Overview")
    if not analytics["exam_summary_df"].empty:
        st.dataframe(analytics["exam_summary_df"], width="stretch")
    else:
        st.info("No exam data available yet.")

    st.divider()
    st.subheader("Approved Assessment Score Distribution")
    approved_df = analytics["approved_scores_df"]
    if not approved_df.empty:
        fig = px.histogram(
            approved_df,
            x="score_pct",
            nbins=10,
            title="Score Percentage Distribution",
            labels={"score_pct": "Score (%)"},
        )
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("No approved assessments available yet.")

    st.divider()
    st.subheader("Criterion-Level Performance")
    if not analytics["criterion_df"].empty:
        st.dataframe(analytics["criterion_df"], width="stretch")
    else:
        st.info("No criterion evaluations recorded yet.")


elif page == "Rubric Review":
    st.header("👥 Collaborative Rubric Review")

    exams = get_exams_for_dropdown()

    if not exams:
        st.warning("Create an exam first.")
    else:
        exam_options = {exam[1]: exam[0] for exam in exams}

        selected_exam = st.selectbox(
            "Select examination",
            list(exam_options.keys())
        )

        exam_id = exam_options[selected_exam]

        status = get_rubric_approval_status(exam_id)
        reviews = get_rubric_reviews(exam_id)

        st.info(
            f"Current Rubric Version: "
            f"v{status['rubric_version']}"
        )

        st.subheader("Approval Status")

        st.progress(
            min(
                status["approved_count"] /
                max(status["required_approvals"], 1),
                1.0
            )
        )

        st.write(
            f"Approvals: {status['approved_count']} / "
            f"{status['required_approvals']}"
        )

        if status["status"] == "Approved":
            st.success("Rubric approved!")
        elif status["status"] == "Changes Requested":
            st.error("Changes have been requested.")
        else:
            st.warning("Waiting for teacher approvals.")

        st.divider()

        st.subheader("Review the Examination Rubric")

        questions = get_questions_for_exam(exam_id)

        if not questions:
            st.warning("No questions have been added to this exam.")
        else:
            for question in questions:
                question_id = question[0]

                st.markdown(
                    f"### Question {question[1]} "
                    f"({question[3]} marks)"
                )
                st.write(question[2])

                criteria = get_criteria(question_id)

                if not criteria:
                    st.info("No criteria added yet.")
                else:
                    for criterion in criteria:
                        st.markdown(
                            f"**{criterion[0]} — {criterion[2]} marks**"
                        )
                        st.write(criterion[1])

                        st.caption(
                            f"Keywords: {criterion[3]}"
                        )

                        if criterion[4]:
                            st.caption(
                                f"Misconceptions: {criterion[4]}"
                            )

                st.divider()

        st.subheader("Previous Teacher Decisions")

        if reviews:
            for review in reviews:
                teacher, decision, comments, category, reviewed_at, version = review

                st.markdown(f"**{teacher}**")

                if decision == "Approved":
                    st.success(f"Approved — Version {version}")
                else:
                    st.error(f"Changes Requested — Version {version}")
                    st.write(f"**Category:** {category}")

                if comments:
                    st.write(f"**Feedback:** {comments}")

                st.caption(f"Reviewed: {reviewed_at}")

                if version != status["rubric_version"]:
                    st.caption("This decision belongs to an older rubric version.")

                st.divider()
        else:
            st.info("No teacher reviews yet.")
        
        st.divider()


        st.divider()
        st.subheader("Change-Request Dashboard")

        open_requests = get_change_requests(exam_id, "Open")
        addressed_requests = get_change_requests(exam_id, "Addressed")

        st.write(f"Open requests: {len(open_requests)}")
        st.write(f"Addressed requests: {len(addressed_requests)}")

        if open_requests:
            for request in open_requests:
                (
                    request_id,
                    teacher,
                    version,
                    category,
                    comments,
                    request_status,
                    resolution_notes,
                    created_at
                ) = request

                with st.expander(
                    f"Request #{request_id} — {category} — {teacher}"
                ):
                    st.write(f"**Rubric version:** {version}")
                    st.write(f"**Teacher feedback:** {comments}")
                    st.caption(f"Submitted: {created_at}")

                    resolution = st.text_area(
                        "How was this issue addressed?",
                        key=f"resolution_{request_id}"
                    )

                    if st.button(
                        "Mark as Addressed",
                        key=f"resolve_{request_id}"
                    ):
                        try:
                            resolve_change_request(
                                request_id,
                                resolution
                            )
                            st.success("Request marked as addressed.")
                            st.rerun()
                        except Exception as error:
                            st.error(str(error))
        else:
            st.success("There are no open change requests.")

        if addressed_requests:
            st.subheader("Previously Addressed Requests")

            for request in addressed_requests:
                with st.expander(
                    f"Request #{request[0]} — {request[3]}"
                ):
                    st.write(f"**Teacher:** {request[1]}")
                    st.write(f"**Original feedback:** {request[4]}")
                    st.write(f"**Resolution:** {request[6]}")
                    st.write(f"**Original rubric version:** {request[2]}")


        st.subheader("Submit Your Review")

        teacher_name = st.text_input("Teacher name", key="rubric_teacher_name")

        previous_review = None

        if teacher_name.strip():
            previous_review = next(
                (
                    review for review in reviews
                    if review[0].strip().lower() == teacher_name.strip().lower()
                    and review[5] == status["rubric_version"]
                ),
                None
            )

            if previous_review:
                st.info(
                    f"You previously submitted: {previous_review[1]}"
                )
            else:
                st.caption("You have not reviewed this rubric version yet.")
        
        decision = st.radio(
            "Your decision",
            ["Approved", "Request Changes"],
            key="rubric_decision"
        )

        change_category = "General"

        if decision == "Request Changes":
            change_category = st.selectbox(
                "What needs to be changed?",
                [
                    "Incorrect marking criteria",
                    "Marks distribution issue",
                    "Missing concept or keyword",
                    "Incorrect reference answer",
                    "Unclear question or instructions",
                    "Other"
                ],
                key="rubric_change_category"
            )

        comments = st.text_area(
            "Explain your decision or suggested changes",
            key="rubric_review_comments"
        )

        if st.button("Submit Review", type="primary", disabled = previous_review is not None, key="submit_rubric_review_button"):
            if not teacher_name.strip():
                st.error("Please enter your name.")

            elif decision == "Request Changes" and not comments.strip():
                st.error("Please explain what needs to change.")

            else:
                try:
                    submit_rubric_review(
                        exam_id,
                        teacher_name.strip(),
                        decision,
                        comments.strip(),
                        change_category
                    )

                    st.success("Your review has been submitted!")
                    st.rerun()
                except Exception as error:
                    st.error(f"Unable to submit review: {error}")