import { useEffect, useState, type FormEvent } from 'react';
import { api, type Exam, type RubricReviewData } from '../api/client';
import { DataState, Notice, PageHeader, StatusBadge } from '../components/UI';

const CHANGE_CATEGORIES = [
  'Incorrect marking criteria',
  'Marks distribution issue',
  'Missing concept or keyword',
  'Incorrect reference answer',
  'Unclear question or instructions',
  'Other',
];

export function RubricReviewPage() {
  const [exams, setExams] = useState<Exam[]>([]);
  const [examId, setExamId] = useState<number | ''>('');
  const [reviewData, setReviewData] = useState<RubricReviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ tone: 'success' | 'error'; text: string } | null>(null);

  const [teacherName, setTeacherName] = useState('');
  const [decision, setDecision] = useState<'Approved' | 'Request Changes'>('Approved');
  const [category, setCategory] = useState(CHANGE_CATEGORIES[0]);
  const [comments, setComments] = useState('');
  const [resolutions, setResolutions] = useState<Record<number, string>>({});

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

  async function loadReview(id: number) {
    try {
      const data = await api.getRubricReview(id);
      setReviewData(data);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  useEffect(() => {
    if (examId) void loadReview(Number(examId));
  }, [examId]);

  async function handleSubmitReview(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    try {
      await api.submitRubricReview(Number(examId), {
        teacher_name: teacherName,
        decision,
        comments,
        change_category: decision === 'Request Changes' ? category : 'General',
      });
      setComments('');
      setFeedback({ tone: 'success', text: 'Your review has been submitted.' });
      await loadReview(Number(examId));
    } catch (err) {
      setFeedback({ tone: 'error', text: (err as Error).message });
    }
  }

  async function handleResolve(requestId: number) {
    setFeedback(null);
    try {
      await api.resolveChangeRequest(requestId, resolutions[requestId] || '');
      setFeedback({ tone: 'success', text: 'Change request marked as addressed.' });
      await loadReview(Number(examId));
    } catch (err) {
      setFeedback({ tone: 'error', text: (err as Error).message });
    }
  }

  const previousReview = reviewData?.reviews.find(
    (r) =>
      teacherName.trim() &&
      r.teacher_name.trim().toLowerCase() === teacherName.trim().toLowerCase() &&
      r.reviewed_version === reviewData.status.rubric_version,
  );

  return (
    <div className="page-transition">
      <PageHeader title="Collaborative Rubric Review" subtitle="Inspect rubric versions, track teacher approvals, and resolve change requests." />

      <DataState loading={loading} error={error} empty={exams.length === 0} emptyMessage="Create an exam first." data={exams}>
        {(examList) => (
          <div className="form-stack">
            {feedback && <Notice tone={feedback.tone}>{feedback.text}</Notice>}

            <label className="field">
              <span className="field-label">Select Examination</span>
              <select className="field-control" value={examId} onChange={(e) => setExamId(Number(e.target.value))}>
                {examList.map((ex) => (
                  <option key={ex.id} value={ex.id}>{ex.exam_name}</option>
                ))}
              </select>
            </label>

            {reviewData && (
              <>
                <div className="surface-card form-stack">
                  <div className="row-gap" style={{ justifyContent: 'space-between' }}>
                    <div>
                      <span className="muted">Rubric Version v{reviewData.status.rubric_version}</span>
                      <p style={{ margin: 'var(--space-1) 0 0', fontWeight: 600 }}>
                        Approvals: {reviewData.status.approved_count} / {reviewData.status.required_approvals}
                      </p>
                    </div>
                    <StatusBadge status={reviewData.status.status} />
                  </div>
                  <div className="progress-track">
                    <div
                      className="progress-fill"
                      style={{
                        transform: `scaleX(${Math.min(
                          reviewData.status.approved_count / Math.max(reviewData.status.required_approvals, 1),
                          1,
                        )})`,
                      }}
                    />
                  </div>
                </div>

                <div className="surface-card form-stack">
                  <h2 className="section-title" style={{ margin: 0 }}>Examination Rubric</h2>
                  {reviewData.questions.length === 0 ? (
                    <p className="muted">No questions have been added to this exam.</p>
                  ) : (
                    reviewData.questions.map((q) => (
                      <div key={q.id} className="surface-muted form-stack">
                        <strong>Question {q.question_number} ({q.max_marks} marks)</strong>
                        <p style={{ margin: 0 }}>{q.question_text}</p>
                        {q.criteria.map((c) => (
                          <div key={c.id} style={{ borderTop: '1px solid var(--color-border)', paddingTop: 'var(--space-2)' }}>
                            <strong>{c.criterion_name} — {c.max_marks} marks</strong>
                            <p className="muted" style={{ margin: 'var(--space-1) 0 0' }}>{c.description}</p>
                            {c.keywords && <p className="muted" style={{ margin: 'var(--space-1) 0 0' }}>Keywords: {c.keywords}</p>}
                          </div>
                        ))}
                      </div>
                    ))
                  )}
                </div>

                <div className="surface-card form-stack">
                  <h2 className="section-title" style={{ margin: 0 }}>
                    Change Requests ({reviewData.open_requests.length} Open · {reviewData.addressed_requests.length} Addressed)
                  </h2>
                  {reviewData.open_requests.length === 0 ? (
                    <p className="muted">No open change requests.</p>
                  ) : (
                    reviewData.open_requests.map((req) => (
                      <div key={req.id} className="surface-muted form-stack">
                        <div className="row-gap" style={{ justifyContent: 'space-between' }}>
                          <strong>Request #{req.id} — {req.category} — {req.teacher_name}</strong>
                          <StatusBadge status={req.status} />
                        </div>
                        <p style={{ margin: 0 }}>{req.comments}</p>
                        <input
                          className="field-control"
                          placeholder="How was this issue addressed?"
                          value={resolutions[req.id] || ''}
                          onChange={(e) => setResolutions((prev) => ({ ...prev, [req.id]: e.target.value }))}
                        />
                        <div>
                          <button type="button" className="btn btn-secondary" onClick={() => handleResolve(req.id)}>
                            Mark as Addressed
                          </button>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                <form className="surface-card form-stack" onSubmit={handleSubmitReview}>
                  <h2 className="section-title" style={{ margin: 0 }}>Submit Your Review</h2>
                  <label className="field">
                    <span className="field-label">Teacher Name</span>
                    <input className="field-control" value={teacherName} onChange={(e) => setTeacherName(e.target.value)} />
                  </label>
                  {previousReview && (
                    <Notice tone="info">You previously submitted: {previousReview.decision} on this version.</Notice>
                  )}
                  <div className="form-grid-2">
                    <label className="field">
                      <span className="field-label">Decision</span>
                      <select className="field-control" value={decision} onChange={(e) => setDecision(e.target.value as 'Approved' | 'Request Changes')}>
                        <option value="Approved">Approved</option>
                        <option value="Request Changes">Request Changes</option>
                      </select>
                    </label>
                    {decision === 'Request Changes' && (
                      <label className="field">
                        <span className="field-label">Category</span>
                        <select className="field-control" value={category} onChange={(e) => setCategory(e.target.value)}>
                          {CHANGE_CATEGORIES.map((cat) => (
                            <option key={cat} value={cat}>{cat}</option>
                          ))}
                        </select>
                      </label>
                    )}
                  </div>
                  <label className="field">
                    <span className="field-label">Comments</span>
                    <textarea className="field-control" value={comments} onChange={(e) => setComments(e.target.value)} />
                  </label>
                  <div>
                    <button type="submit" className="btn btn-primary" disabled={Boolean(previousReview)}>
                      Submit Review
                    </button>
                  </div>
                </form>
              </>
            )}
          </div>
        )}
      </DataState>
    </div>
  );
}
