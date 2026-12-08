import { useEffect, useState, type FormEvent } from 'react';
import { api, type AssessmentSummary } from '../api/client';
import { DataState, Notice, PageHeader, StatusBadge } from '../components/UI';

export function TeacherReviewPage() {
  const [pending, setPending] = useState<AssessmentSummary[]>([]);
  const [runId, setRunId] = useState<number | ''>('');
  const [detail, setDetail] = useState<Awaited<ReturnType<typeof api.getAssessmentDetail>> | null>(null);
  const [marksMap, setMarksMap] = useState<Record<string, number>>({});
  const [feedback, setFeedback] = useState('');
  const [reviewerName, setReviewerName] = useState('');

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<{ tone: 'success' | 'error'; text: string } | null>(null);

  async function loadPending() {
    setLoading(true);
    try {
      const list = await api.listAssessments('Pending Review');
      setPending(list);
      setRunId(list.length > 0 ? list[0].run_id : '');
      if (list.length === 0) setDetail(null);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadPending();
  }, []);

  useEffect(() => {
    if (!runId) return;
    api
      .getAssessmentDetail(Number(runId))
      .then((res) => {
        setDetail(res);
        const initial: Record<string, number> = {};
        for (const c of res.criteria) {
          initial[c.criterion_name] = Number((c.awarded_marks ?? c.suggested_marks).toFixed(2));
        }
        setMarksMap(initial);
      })
      .catch((err: Error) => setError(err.message));
  }, [runId]);

  async function handleFinalize(e: FormEvent) {
    e.preventDefault();
    if (!detail) return;
    setActionMsg(null);
    try {
      const edited_marks = detail.criteria.map((c) => ({
        criterion_name: c.criterion_name,
        marks: marksMap[c.criterion_name] ?? c.suggested_marks,
      }));
      const res = await api.finalizeAssessment(detail.run_id, {
        edited_marks,
        feedback,
        reviewer_name: reviewerName.trim() || undefined,
      });
      setFeedback('');
      setActionMsg({ tone: 'success', text: `Assessment approved. Final marks: ${res.final_marks.toFixed(2)}` });
      await loadPending();
    } catch (err) {
      setActionMsg({ tone: 'error', text: (err as Error).message });
    }
  }

  return (
    <div className="page-transition">
      <PageHeader title="Teacher Review & Approval" subtitle="Verify AI-suggested criterion marks and finalize student grades." />

      {actionMsg && <div style={{ marginBottom: 'var(--space-4)' }}><Notice tone={actionMsg.tone}>{actionMsg.text}</Notice></div>}

      <DataState loading={loading} error={error} empty={pending.length === 0} emptyMessage="No assessments waiting for review." data={pending}>
        {(list) => (
          <div className="form-stack">
            <label className="field">
              <span className="field-label">Select Assessment</span>
              <select className="field-control" value={runId} onChange={(e) => setRunId(Number(e.target.value))}>
                {list.map((a) => (
                  <option key={a.run_id} value={a.run_id}>
                    Review #{a.run_id} | {a.student_identifier} | Suggested: {a.total_suggested_marks.toFixed(2)} marks
                  </option>
                ))}
              </select>
            </label>

            {detail && (
              <form className="form-stack" onSubmit={handleFinalize}>
                <div className="surface-muted form-stack">
                  <div className="row-gap" style={{ justifyContent: 'space-between' }}>
                    <strong>Student: {detail.submission.student_identifier}</strong>
                    <StatusBadge status={detail.submission.status} />
                  </div>
                  <p style={{ margin: 0 }}>{detail.submission.answer_text}</p>
                </div>

                {detail.criteria.map((c) => (
                  <div key={c.criterion_name} className="surface-card form-stack">
                    <div className="row-gap" style={{ justifyContent: 'space-between' }}>
                      <h2 className="section-title" style={{ margin: 0 }}>{c.criterion_name}</h2>
                      <StatusBadge status={c.review_required ? 'Inspect Carefully' : 'Suggested'} />
                    </div>
                    <p className="muted" style={{ margin: 0 }}>
                      AI suggestion: {c.suggested_marks.toFixed(2)} / {c.max_marks.toFixed(2)} · Similarity: {(c.similarity * 100).toFixed(1)}%
                    </p>
                    <p style={{ margin: 0 }}><strong>Evidence:</strong> {c.evidence}</p>
                    {c.detected_misconceptions && <Notice tone="error">Misconceptions: {c.detected_misconceptions}</Notice>}
                    <label className="field">
                      <span className="field-label">Teacher-Awarded Marks (max {c.max_marks})</span>
                      <input
                        className="field-control"
                        type="number"
                        min={0}
                        max={c.max_marks}
                        step={0.01}
                        value={marksMap[c.criterion_name] ?? c.suggested_marks}
                        onChange={(e) =>
                          setMarksMap((prev) => ({ ...prev, [c.criterion_name]: Number(e.target.value) }))
                        }
                      />
                    </label>
                  </div>
                ))}

                <div className="surface-card form-stack">
                  <label className="field">
                    <span className="field-label">Reviewer Name (optional)</span>
                    <input className="field-control" value={reviewerName} onChange={(e) => setReviewerName(e.target.value)} />
                  </label>
                  <label className="field">
                    <span className="field-label">Teacher Feedback (optional)</span>
                    <textarea className="field-control" value={feedback} onChange={(e) => setFeedback(e.target.value)} />
                  </label>
                  <div>
                    <button type="submit" className="btn btn-primary">Approve Final Assessment</button>
                  </div>
                </div>
              </form>
            )}
          </div>
        )}
      </DataState>
    </div>
  );
}
