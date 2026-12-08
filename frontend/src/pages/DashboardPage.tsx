import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { api, type DashboardData } from '../api/client';
import { AnimatedNumber, DataState, EmptyIllustration, ProgressRing, Reveal, StatusBadge } from '../components/UI';

gsap.registerPlugin(ScrollTrigger);

const MARQUEE_ITEMS = [
  'Semantic Similarity',
  'NLI Contradiction Detection',
  'Reference Consensus',
  'Collaborative Rubrics',
  'Auditable Grading',
];

const WORKFLOW_PANELS = [
  { title: 'Define Rubric', desc: 'Configure questions, weighted criteria, keywords, misconceptions, and reference answers.' },
  { title: 'Approve Standard', desc: 'Collaborative teachers review versioned rubrics and resolve change requests before scoring.' },
  { title: 'AI Evaluation', desc: 'MiniLM embeddings and DeBERTa NLI models score concepts and flag contradictions.' },
  { title: 'Teacher Finalize', desc: 'Educators adjust criterion marks, add feedback, and publish final institutional grades.' },
];

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api
      .getDashboard()
      .then(setData)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!data || !rootRef.current) return;
    const mm = gsap.matchMedia();
    mm.add('(prefers-reduced-motion: no-preference)', () => {
      const ctx = gsap.context(() => {
        gsap.from('.hero-band', {
          y: 16,
          opacity: 0,
          duration: 0.45,
          ease: 'power3.out',
        });
        gsap.from('.bento-card', {
          y: 18,
          opacity: 0,
          duration: 0.4,
          stagger: 0.06,
          ease: 'power2.out',
          scrollTrigger: {
            trigger: '.bento-grid',
            start: 'top 88%',
            once: true,
          },
        });
      }, rootRef);
      return () => ctx.revert();
    });
    return () => mm.revert();
  }, [data]);

  return (
    <div ref={rootRef} className="page-transition">
      <section className="hero-band">
        <h1 className="hero-title">
          Grade answers with <span className="hero-accent-word">precision.</span>
        </h1>
        <p className="hero-subtitle">
          Standardized rubric evaluation, semantic answer analysis, and auditable teacher review in one studio workspace.
        </p>
        <div className="hero-actions">
          <Link to="/exams/new" className="btn btn-primary">Create Exam</Link>
          <Link to="/assess" className="btn btn-secondary">Run AI Assessment</Link>
        </div>
      </section>

      <div className="marquee-wrap" aria-hidden="true">
        <div className="marquee-track">
          {[...MARQUEE_ITEMS, ...MARQUEE_ITEMS].map((item, idx) => (
            <span key={idx}>{item}</span>
          ))}
        </div>
      </div>

      <DataState loading={loading} error={error} data={data} empty={false}>
        {(dash) => {
          const reviewed = Math.max(0, dash.total_assessments - dash.pending_reviews);
          const completionPct = dash.total_assessments > 0 ? (reviewed / dash.total_assessments) * 100 : 0;

          return (
            <>
              <section className="bento-grid" aria-label="Assessment Overview">
                <div className="bento-card bento-lime bento-span-2">
                  <div>
                    <p className="metric-label" style={{ color: 'var(--color-forest)' }}>Total Exams</p>
                    <p className="metric-value"><AnimatedNumber value={dash.total_exams} /></p>
                  </div>
                  <p style={{ margin: 0, fontWeight: 600 }}>
                    Semantic &amp; concept scoring calibrated against teacher-approved reference answers.
                  </p>
                </div>

                <div className="bento-card bento-paper bento-span-1">
                  <div className="row-gap" style={{ justifyContent: 'space-between' }}>
                    <div>
                      <p className="metric-label">Assessments</p>
                      <p className="metric-value"><AnimatedNumber value={dash.total_assessments} /></p>
                    </div>
                    <ProgressRing percent={completionPct} />
                  </div>
                  <p className="muted" style={{ margin: 0 }}>Finalization progress</p>
                </div>

                <div className="bento-card bento-amber bento-span-1">
                  <div>
                    <p className="metric-label" style={{ color: 'var(--color-text)' }}>Pending Reviews</p>
                    <p className="metric-value"><AnimatedNumber value={dash.pending_reviews} /></p>
                  </div>
                  <div>
                    <StatusBadge status={dash.pending_reviews > 0 ? 'Pending Review' : 'Clear'} />
                  </div>
                </div>

                <div className="bento-card bento-dark bento-span-1">
                  <h3 style={{ fontSize: 'var(--text-subheading)' }}>NLI Contradictions</h3>
                  <p style={{ margin: 0, opacity: 0.85 }}>
                    Detects conflicting student claims with DeBERTa cross-encoders and flags them for review.
                  </p>
                </div>

                <div className="bento-card bento-paper bento-span-2">
                  <h3 style={{ fontSize: 'var(--text-subheading)' }}>Collaborative Governance</h3>
                  <p className="muted" style={{ margin: 0 }}>
                    Versioned rubrics enforce multi-teacher approvals and change-request resolution before any AI evaluation runs.
                  </p>
                </div>

                <div className="bento-card bento-lime bento-span-1">
                  <h3 style={{ fontSize: 'var(--text-subheading)' }}>Human-in-the-Loop</h3>
                  <p style={{ margin: 0 }}>
                    Every AI-suggested mark stays editable until finalized by an educator.
                  </p>
                </div>
              </section>

              <Reveal>
                <section className="section-block">
                  <h2 className="section-title">How Assessment Works</h2>
                  <div className="h-accordion">
                    {WORKFLOW_PANELS.map((w) => (
                      <div key={w.title} className="h-accordion-panel" tabIndex={0}>
                        <strong style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-subheading)' }}>{w.title}</strong>
                        <p className="muted" style={{ margin: 0 }}>{w.desc}</p>
                      </div>
                    ))}
                  </div>
                </section>
              </Reveal>

              <Reveal delay={60}>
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
                <span>GradeMind · Neo-Editorial Assessment Studio</span>
                <div className="row-gap">
                  <span className="num">Exams: {dash.total_exams} · Finalized: {reviewed}</span>
                  <Link to="/analytics" className="btn btn-primary">View Analytics</Link>
                </div>
              </footer>
            </>
          );
        }}
      </DataState>
    </div>
  );
}
