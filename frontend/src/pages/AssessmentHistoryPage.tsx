import { useEffect, useState } from 'react';
import { api, type AssessmentSummary } from '../api/client';
import { DataState, PageHeader } from '../components/UI';

export function AssessmentHistoryPage() {
  const [approved, setApproved] = useState<AssessmentSummary[]>([]);
  const [runId, setRunId] = useState<number | ''>('');
  const [history, setHistory] = useState<Awaited<ReturnType<typeof api.getAssessmentHistory>> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listAssessments('Approved')
      .then((list) => {
        setApproved(list);
        if (list.length > 0) setRunId(list[0].run_id);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!runId) return;
    api.getAssessmentHistory(Number(runId)).then(setHistory).catch((err: Error) => setError(err.message));
  }, [runId]);

  return (
    <div className="page-transition">
      <PageHeader title="Assessment History" subtitle="Compare AI-suggested scores with finalized teacher grades." />

      <DataState loading={loading} error={error} empty={approved.length === 0} emptyMessage="No approved assessments available yet." data={approved}>
        {(list) => (
          <div className="form-stack">
            <label className="field">
              <span className="field-label">Select an Assessment</span>
              <select className="field-control" value={runId} onChange={(e) => setRunId(Number(e.target.value))}>
                {list.map((a) => (
                  <option key={a.run_id} value={a.run_id}>
                    Review #{a.run_id} | {a.student_identifier} | Final: {(a.final_marks ?? 0).toFixed(2)} marks
                  </option>
                ))}
              </select>
            </label>

            {history && (
              <div className="form-stack">
                <div className="metrics-row" style={{ marginBottom: 0 }}>
                  <div className="metric-tile">
                    <p className="metric-label">Student</p>
                    <p className="metric-value" style={{ fontSize: 'var(--text-subheading)' }}>{history.student_identifier}</p>
                  </div>
                  <div className="metric-tile">
                    <p className="metric-label">AI Suggested Marks</p>
                    <p className="metric-value">{history.ai_total.toFixed(2)}</p>
                  </div>
                  <div className="metric-tile">
                    <p className="metric-label">Teacher Final Marks</p>
                    <p className="metric-value">{history.final_marks.toFixed(2)}</p>
                  </div>
                </div>

                <div className="surface-muted">
                  <span className="field-label">Student Answer</span>
                  <p style={{ margin: 'var(--space-1) 0 0' }}>{history.answer_text}</p>
                </div>

                {history.criteria.map((c, idx) => (
                  <div key={idx} className="surface-card form-stack">
                    <h2 className="section-title" style={{ margin: 0 }}>{c.criterion_name}</h2>
                    <p className="muted num" style={{ margin: 0 }}>
                      AI Suggested: {c.suggested_marks.toFixed(2)} / {c.max_marks.toFixed(2)} · Teacher Awarded:{' '}
                      {c.awarded_marks !== null ? `${c.awarded_marks.toFixed(2)} / ${c.max_marks.toFixed(2)}` : 'Not recorded'}
                    </p>
                    <p style={{ margin: 0 }}><strong>AI Evidence:</strong> {c.evidence}</p>
                  </div>
                ))}

                <div className="surface-card">
                  <span className="field-label">Teacher Feedback</span>
                  <p style={{ margin: 'var(--space-1) 0 var(--space-2)' }}>{history.feedback || 'No feedback provided.'}</p>
                  <p className="muted" style={{ margin: 0, fontSize: 'var(--text-caption)' }}>
                    Assessed: {history.assessed_at} · Reviewed: {history.reviewed_at}
                  </p>
                </div>
              </div>
            )}
          </div>
        )}
      </DataState>
    </div>
  );
}
