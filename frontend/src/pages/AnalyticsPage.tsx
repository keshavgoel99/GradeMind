import { useEffect, useState } from 'react';
import { api, type AnalyticsData } from '../api/client';
import { AnimatedNumber, DataState, EmptyIllustration, PageHeader, ProgressRing, ScoreBarChart } from '../components/UI';

export function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getAnalytics()
      .then(setData)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="page-transition">
      <PageHeader title="Institutional Analytics" subtitle="Exam throughput, score distributions, and AI-teacher alignment." />

      <DataState loading={loading} error={error} data={data} empty={false}>
        {(analytics) => (
          <div className="form-stack">
            <div className="metrics-row" style={{ marginBottom: 0 }}>
              <div className="metric-tile">
                <div>
                  <p className="metric-label">Total Exams</p>
                  <p className="metric-value"><AnimatedNumber value={analytics.summary.total_exams} /></p>
                </div>
              </div>
              <div className="metric-tile">
                <div>
                  <p className="metric-label">Submissions</p>
                  <p className="metric-value"><AnimatedNumber value={analytics.summary.total_submissions} /></p>
                </div>
              </div>
              <div className="metric-tile">
                <div>
                  <p className="metric-label">Approved</p>
                  <p className="metric-value"><AnimatedNumber value={analytics.summary.approved_assessments} /></p>
                </div>
              </div>
              <div className="metric-tile">
                <div>
                  <p className="metric-label">Average Score</p>
                  <p className="metric-value"><AnimatedNumber value={analytics.summary.avg_score_pct} decimals={1} suffix="%" /></p>
                </div>
                <ProgressRing percent={analytics.summary.avg_score_pct} />
              </div>
            </div>

            <p className="muted num" style={{ margin: 0 }}>
              Pending reviews: {analytics.summary.pending_reviews} · Avg Teacher - AI delta:{' '}
              {analytics.summary.avg_ai_teacher_delta >= 0 ? '+' : ''}
              {analytics.summary.avg_ai_teacher_delta.toFixed(2)} marks
            </p>

            <div className="section-block">
              <h2 className="section-title">Approved Score Distribution</h2>
              {analytics.approved_scores.length === 0 ? (
                <div className="empty-state">
                  <EmptyIllustration />
                  <p className="muted" style={{ margin: 0 }}>No approved assessments available yet.</p>
                </div>
              ) : (
                <div className="surface-card">
                  <ScoreBarChart
                    items={analytics.approved_scores.slice(0, 12).map((s) => ({
                      label: s.student_identifier,
                      value: s.score_pct,
                    }))}
                  />
                </div>
              )}
            </div>

            <div className="section-block">
              <h2 className="section-title">Exam Overview</h2>
              {analytics.exam_summary.length === 0 ? (
                <div className="empty-state">
                  <EmptyIllustration />
                  <p className="muted" style={{ margin: 0 }}>No exam data available yet.</p>
                </div>
              ) : (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Exam</th>
                        <th>Subject</th>
                        <th>Submissions</th>
                        <th>Approved</th>
                        <th>Pending</th>
                        <th>Avg Final</th>
                        <th>Avg AI</th>
                      </tr>
                    </thead>
                    <tbody>
                      {analytics.exam_summary.map((row, idx) => (
                        <tr key={idx}>
                          <td>{row.exam_name}</td>
                          <td>{row.subject}</td>
                          <td className="num">{row.submissions}</td>
                          <td className="num">{row.approved}</td>
                          <td className="num">{row.pending}</td>
                          <td className="num">{row.avg_final_marks}</td>
                          <td className="num">{row.avg_ai_marks}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="section-block">
              <h2 className="section-title">Criterion-Level Performance</h2>
              {analytics.criterion_stats.length === 0 ? (
                <div className="empty-state">
                  <EmptyIllustration />
                  <p className="muted" style={{ margin: 0 }}>No criterion evaluations recorded yet.</p>
                </div>
              ) : (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Criterion</th>
                        <th>Evaluations</th>
                        <th>Avg Similarity</th>
                        <th>Review Flagged</th>
                        <th>Avg Score</th>
                      </tr>
                    </thead>
                    <tbody>
                      {analytics.criterion_stats.map((c, idx) => (
                        <tr key={idx}>
                          <td>{c.criterion_name}</td>
                          <td className="num">{c.evaluations}</td>
                          <td className="num">{c.avg_similarity_pct}%</td>
                          <td className="num">{c.review_flag_pct}%</td>
                          <td className="num">{c.avg_score_pct}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}
      </DataState>
    </div>
  );
}
