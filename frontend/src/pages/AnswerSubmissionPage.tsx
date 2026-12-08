import { useEffect, useState, type FormEvent } from 'react';
import { api, type Exam, type Question, type Submission } from '../api/client';
import { DataState, Notice, PageHeader, StatusBadge } from '../components/UI';

export function AnswerSubmissionPage() {
  const [exams, setExams] = useState<Exam[]>([]);
  const [examId, setExamId] = useState<number | ''>('');
  const [questions, setQuestions] = useState<Question[]>([]);
  const [questionId, setQuestionId] = useState<number | ''>('');
  const [submissions, setSubmissions] = useState<Submission[]>([]);

  const [studentId, setStudentId] = useState('');
  const [answerText, setAnswerText] = useState('');
  const [allowResubmit, setAllowResubmit] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ tone: 'success' | 'error'; text: string } | null>(null);

  useEffect(() => {
    api
      .listExams()
      .then((list) => {
        setExams(list);
        if (list.length > 0) setExamId(list[0].id);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!examId) return;
    api
      .listQuestions(Number(examId))
      .then((qs) => {
        setQuestions(qs);
        if (qs.length > 0) setQuestionId(qs[0].id);
        else {
          setQuestionId('');
          setSubmissions([]);
        }
      })
      .catch((err: Error) => setError(err.message));
  }, [examId]);

  useEffect(() => {
    if (!questionId) return;
    api.listSubmissions(Number(questionId)).then(setSubmissions).catch((err: Error) => setError(err.message));
  }, [questionId]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    try {
      await api.createSubmission(Number(questionId), {
        student_identifier: studentId,
        answer_text: answerText,
        allow_resubmit: allowResubmit,
      });
      setStudentId('');
      setAnswerText('');
      setFeedback({ tone: 'success', text: 'Student answer saved successfully.' });
      setSubmissions(await api.listSubmissions(Number(questionId)));
    } catch (err) {
      setFeedback({ tone: 'error', text: (err as Error).message });
    }
  }

  return (
    <div className="page-transition">
      <PageHeader title="Student Answer Submission" subtitle="Record student responses per examination question." />

      <DataState loading={loading} error={error} empty={exams.length === 0} emptyMessage="Create an exam first." data={exams}>
        {(examList) => (
          <div className="form-stack">
            {feedback && <Notice tone={feedback.tone}>{feedback.text}</Notice>}

            <div className="form-grid-2">
              <label className="field">
                <span className="field-label">Select Examination</span>
                <select className="field-control" value={examId} onChange={(e) => setExamId(Number(e.target.value))}>
                  {examList.map((ex) => (
                    <option key={ex.id} value={ex.id}>{ex.exam_name}</option>
                  ))}
                </select>
              </label>
              <label className="field">
                <span className="field-label">Select Question</span>
                <select className="field-control" value={questionId} onChange={(e) => setQuestionId(Number(e.target.value))}>
                  {questions.map((q) => (
                    <option key={q.id} value={q.id}>Q{q.question_number}: {q.question_text.slice(0, 60)}</option>
                  ))}
                </select>
              </label>
            </div>

            {questions.length === 0 ? (
              <Notice tone="info">Add questions to this exam first.</Notice>
            ) : (
              <>
                <form className="surface-card form-stack" onSubmit={handleSubmit}>
                  <label className="field">
                    <span className="field-label">Student Identifier</span>
                    <input className="field-control" placeholder="Example: BCA001" value={studentId} onChange={(e) => setStudentId(e.target.value)} />
                  </label>
                  <label className="field">
                    <span className="field-label">Student Answer</span>
                    <textarea className="field-control" placeholder="Enter the student's answer here..." value={answerText} onChange={(e) => setAnswerText(e.target.value)} />
                  </label>
                  <label className="row-gap" style={{ cursor: 'pointer' }}>
                    <input type="checkbox" checked={allowResubmit} onChange={(e) => setAllowResubmit(e.target.checked)} />
                    <span>Allow updating an existing unapproved submission</span>
                  </label>
                  <div>
                    <button type="submit" className="btn btn-primary">Submit Answer</button>
                  </div>
                </form>

                <div className="surface-card form-stack">
                  <h2 className="section-title" style={{ margin: 0 }}>Submitted Answers ({submissions.length})</h2>
                  {submissions.length === 0 ? (
                    <p className="muted">No student answers submitted yet.</p>
                  ) : (
                    <div className="list-clean">
                      {submissions.map((s) => (
                        <div key={s.id} className="surface-muted form-stack">
                          <div className="row-gap" style={{ justifyContent: 'space-between' }}>
                            <strong>Student: {s.student_identifier}</strong>
                            <StatusBadge status={s.status} />
                          </div>
                          <p style={{ margin: 0 }}>{s.answer_text}</p>
                          <span className="muted" style={{ fontSize: 'var(--text-caption)' }}>Submitted: {s.submitted_at}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </>
            )}
          </div>
        )}
      </DataState>
    </div>
  );
}
