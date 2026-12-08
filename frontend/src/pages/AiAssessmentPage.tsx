import { useEffect, useState } from 'react';
import { api, type AssessmentCriterionResult, type Exam, type Question, type Submission } from '../api/client';
import { DataState, Notice, PageHeader, ProgressRing, StatusBadge } from '../components/UI';

export function AiAssessmentPage() {
  const [exams, setExams] = useState<Exam[]>([]);
  const [examId, setExamId] = useState<number | ''>('');
  const [questions, setQuestions] = useState<Question[]>([]);
  const [questionId, setQuestionId] = useState<number | ''>('');
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [submissionId, setSubmissionId] = useState<number | ''>('');

  const [assessment, setAssessment] = useState<{
    run_id: number;
    total_suggested: number;
    total_max: number;
    results: AssessmentCriterionResult[];
  } | null>(null);

  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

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
          setSubmissionId('');
        }
      })
      .catch((err: Error) => setError(err.message));
  }, [examId]);

  useEffect(() => {
    if (!questionId) return;
    api
      .listSubmissions(Number(questionId))
      .then((subs) => {
        setSubmissions(subs);
        if (subs.length > 0) setSubmissionId(subs[0].id);
        else setSubmissionId('');
        setAssessment(null);
      })
      .catch((err: Error) => setError(err.message));
  }, [questionId]);

  async function handleAnalyse() {
    if (!submissionId) return;
    setActionError(null);
    setRunning(true);
    try {
      const res = await api.runAssessment(Number(submissionId));
      setAssessment(res);
    } catch (err) {
      setActionError((err as Error).message);
    } finally {
      setRunning(false);
    }
  }

  const selectedQuestion = questions.find((q) => q.id === Number(questionId));
  const selectedSubmission = submissions.find((s) => s.id === Number(submissionId));

  return (
    <div className="page-transition">
      <PageHeader
        title="AI Assessment Engine"
        subtitle="Experimental semantic, concept, reference-coverage, and contradiction analysis. All suggested marks require teacher review."
      />

      <DataState loading={loading} error={error} empty={exams.length === 0} emptyMessage="Create an examination first." data={exams}>
        {(examList) => (
          <div className="form-stack">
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

            {selectedQuestion && (
              <div className="surface-muted">
                <strong>Question ({selectedQuestion.max_marks} marks)</strong>
                <p style={{ margin: 'var(--space-1) 0 0' }}>{selectedQuestion.question_text}</p>
              </div>
            )}

            {submissions.length === 0 ? (
              <Notice tone="info">No student answers available for this question.</Notice>
            ) : (
              <>
                <label className="field">
                  <span className="field-label">Select Student Answer</span>
                  <select
                    className="field-control"
                    value={submissionId}
                    onChange={(e) => {
                      setSubmissionId(Number(e.target.value));
                      setAssessment(null);
                    }}
                  >
                    {submissions.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.student_identifier} — Submission #{s.id} ({s.status})
                      </option>
                    ))}
                  </select>
                </label>

                {selectedSubmission && (
                  <div className="surface-card form-stack">
                    <div className="row-gap" style={{ justifyContent: 'space-between' }}>
                      <strong>Student Answer</strong>
                      <StatusBadge status={selectedSubmission.status} />
                    </div>
                    <p style={{ margin: 0 }}>{selectedSubmission.answer_text}</p>
                    <div>
                      <button type="button" className="btn btn-primary" disabled={running} onClick={handleAnalyse}>
                        {running ? 'Analysing Answer...' : 'Analyse Answer'}
                      </button>
                    </div>
                  </div>
                )}

                {actionError && <Notice tone="error">{actionError}</Notice>}

                {assessment && (
                  <div className="form-stack">
                    <Notice tone="success">
                      Assessment saved (Review #{assessment.run_id}) — Provisional Total: {assessment.total_suggested.toFixed(2)} / {assessment.total_max.toFixed(2)}
                    </Notice>

                    {assessment.results.map((r, idx) => (
                      <div key={idx} className="surface-card form-stack">
                        <div className="row-gap" style={{ justifyContent: 'space-between' }}>
                          <h2 className="section-title" style={{ margin: 0 }}>{r.criterion}</h2>
                          <StatusBadge status={r.review_required ? 'Review Required' : 'Verified Signal'} />
                        </div>

                        <div className="metrics-row" style={{ marginBottom: 0 }}>
                          <div className="metric-tile">
                            <div>
                              <p className="metric-label">Suggested Marks</p>
                              <p className="metric-value">{r.suggested_marks.toFixed(2)} / {r.max_marks.toFixed(2)}</p>
                            </div>
                            <ProgressRing percent={r.max_marks > 0 ? (r.suggested_marks / r.max_marks) * 100 : 0} />
                          </div>
                          <div className="metric-tile">
                            <div>
                              <p className="metric-label">Semantic Similarity</p>
                              <p className="metric-value">{(r.similarity * 100).toFixed(1)}%</p>
                            </div>
                          </div>
                          {r.concept_coverage !== null && (
                            <div className="metric-tile">
                              <div>
                                <p className="metric-label">Concept Coverage</p>
                                <p className="metric-value">{(r.concept_coverage * 100).toFixed(1)}%</p>
                              </div>
                            </div>
                          )}
                        </div>

                        <div className="form-grid-2">
                          <div>
                            <p className="field-label">Matched Concepts</p>
                            <p className="muted" style={{ margin: 'var(--space-1) 0 0' }}>
                              {r.matched_keywords.length ? r.matched_keywords.join(', ') : 'None'}
                            </p>
                          </div>
                          <div>
                            <p className="field-label">Missing Concepts</p>
                            <p className="muted" style={{ margin: 'var(--space-1) 0 0' }}>
                              {r.missing_keywords.length ? r.missing_keywords.join(', ') : 'None'}
                            </p>
                          </div>
                        </div>

                        {r.detected_misconceptions.length > 0 && (
                          <Notice tone="error">
                            Misconceptions / Contradictions: {r.detected_misconceptions.join('; ')}
                          </Notice>
                        )}

                        <div className="surface-muted">
                          <span className="field-label">Supporting Evidence</span>
                          <p style={{ margin: 'var(--space-1) 0 0' }}>{r.evidence}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        )}
      </DataState>
    </div>
  );
}
