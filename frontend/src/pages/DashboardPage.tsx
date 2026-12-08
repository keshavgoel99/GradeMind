import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, type DashboardData } from '../api/client';
import { AnimatedNumber, DataState, EmptyIllustration, ProgressRing, Reveal, StatusBadge } from '../components/UI';

const FEATURES = [
  {
    title: 'Semantic & Concept Scoring',
    detail: 'Evaluates student answers against rubric criteria, key concepts, and teacher reference answers.',
    icon: (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <circle cx="12" cy="12" r="9" stroke="var(--color-accent)" strokeWidth="1.75" />
        <path d="M8.5 12.5L11 15L15.5 9.5" stroke="var(--color-text)" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
  },
  {
    title: 'NLI Contradiction Detection',
    detail: 'Flags conflicting claims and configured misconceptions for targeted teacher review.',
    icon: (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M12 3L21 19H3L12 3Z" stroke="var(--color-accent)" strokeWidth="1.75" strokeLinejoin="round" />
        <line x1="12" y1="10" x2="12" y2="14" stroke="var(--color-text)" strokeWidth="1.75" strokeLinecap="round" />
      </svg>
    ),
  },
  {
    title: 'Collaborative Governance',
    detail: 'Versioned rubrics with multi-teacher approval gates before AI scoring begins.',
    icon: (
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <rect x="4" y="4" width="16" height="16" rx="3" stroke="var(--color-accent)" strokeWidth="1.75" />
        <line x1="8" y1="9" x2="16" y2="9" stroke="var(--color-text)" strokeWidth="1.75" strokeLinecap="round" />
        <line x1="8" y1="14" x2="13" y2="14" stroke="var(--color-text)" strokeWidth="1.75" strokeLinecap="round" />
      </svg>
    ),
  },
];

const WORKFLOW_STEPS = [
  { step: '01', title: 'Define Rubric', desc: 'Set exam criteria, keywords, and reference answers.' },
  { step: '02', title: 'Approve Standard', desc: 'Review and lock rubric versions collaboratively.' },
  { step: '03', title: 'AI Evaluation', desc: 'Generate criterion-level scores and evidence.' },
  { step: '04', title: 'Teacher Finalize', desc: 'Verify flagged items and publish final grades.' },
];

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getDashboard()
      .then(setData)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="page-transition">
      <section className="hero-band">
        <p className="hero-eyebrow">Institutional Assessment Platform</p>
        <h1 className="hero-title">GradeMind</h1>
        <p className="hero-subtitle">
          Standardized rubric evaluation, semantic answer analysis, and auditable teacher review in one focused workspace.
        </p>
        <div className="hero-actions">
          <Link to="/exams/new" className="btn btn-primary">Create Exam</Link>
          <Link to="/assess" className="btn btn-secondary">Run AI Assessment</Link>
        </div>
      </section>

      <DataState loading={loading} error={error} data={data} empty={false}>
        {(dash) => {
          const reviewed = Math.max(0, dash.total_assessments - dash.pending_reviews);
          const completionPct = dash.total_assessments > 0 ? (reviewed / dash.total_assessments) * 100 : 0;

          return (
            <>
              <div className="metrics-row">
                <div className="metric-tile stagger-item" style={{ animationDelay: '40ms' }}>
                  <div>
                    <p className="metric-label">Total Exams</p>
                    <p className="metric-value"><AnimatedNumber value={dash.total_exams} /></p>
                  </div>
                </div>
                <div className="metric-tile stagger-item" style={{ animationDelay: '90ms' }}>
                  <div>
                    <p className="metric-label">Assessments</p>
                    <p className="metric-value"><AnimatedNumber value={dash.total_assessments} /></p>
                  </div>
                  <ProgressRing percent={completionPct} />
                </div>
                <div className="metric-tile stagger-item" style={{ animationDelay: '140ms' }}>
                  <div>
                    <p className="metric-label">Pending Reviews</p>
                    <p className="metric-value"><AnimatedNumber value={dash.pending_reviews} /></p>
                  </div>
                  <StatusBadge status={dash.pending_reviews > 0 ? 'Pending Review' : 'Clear'} />
                </div>
              </div>

              <Reveal>
                <section className="section-block">
                  <h2 className="section-title">Core Capabilities</h2>
                  <div className="grid-3">
                    {FEATURES.map((f, idx) => (
                      <div key={f.title} className="card-interactive stagger-item form-stack" style={{ animationDelay: `${idx * 60}ms`, gap: 'var(--space-2)' }}>
                        {f.icon}
                        <strong style={{ fontFamily: 'var(--font-display)' }}>{f.title}</strong>
                        <p className="muted" style={{ margin: 0 }}>{f.detail}</p>
                      </div>
                    ))}
                  </div>
                </section>
              </Reveal>

              <Reveal delay={60}>
                <section className="section-block">
                  <h2 className="section-title">How Assessment Works</h2>
                  <div className="grid-4">
                    {WORKFLOW_STEPS.map((w) => (
                      <div key={w.step} className="surface-muted form-stack" style={{ gap: 'var(--space-1)' }}>
                        <span className="num" style={{ color: 'var(--color-accent)', fontWeight: 600 }}>{w.step}</span>
                        <strong>{w.title}</strong>
                        <p className="muted" style={{ margin: 0, fontSize: 'var(--text-caption)' }}>{w.desc}</p>
                      </div>
                    ))}
                  </div>
                </section>
              </Reveal>

              <Reveal delay={90}>
                <section className="section-block">
                  <div className="row-gap" style={{ justifyContent: 'space-between', marginBottom: 'var(--space-4)' }}>
                    <h2 className="section-title" style={{ margin: 0 }}>Recent Exams</h2>
                    <Link to="/rubrics" className="btn btn-secondary">Open Rubric Builder</Link>
                  </div>

                  {dash.exams.length === 0 ? (
                    <div className="empty-state">
                      <EmptyIllustration />
                      <p className="muted" style={{ margin: 0 }}>No exams created yet. Create your first exam to begin.</p>
                    </div>
                  ) : (
                    <div className="list-clean">
                      {dash.exams.map((exam) => (
                        <div key={exam.id} className="list-row">
                          <div>
                            <strong>{exam.exam_name}</strong>
                            <p className="muted" style={{ margin: 'var(--space-1) 0 0' }}>
                              {exam.subject} · {exam.class_name} · <span className="num">{exam.total_marks}</span> Marks
                            </p>
                          </div>
                          <StatusBadge status={exam.assessment_mode} />
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              </Reveal>

              <footer className="app-footer">
                <span>GradeMind · AI-Assisted Institutional Grading</span>
                <span className="num">Exams: {dash.total_exams} · Finalized: {reviewed}</span>
              </footer>
            </>
          );
        }}
      </DataState>
    </div>
  );
}
