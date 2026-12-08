import { useEffect, useRef, useState, type ReactNode } from 'react';

export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <header className="page-header">
      <h1 className="page-title">{title}</h1>
      {subtitle && <p className="page-subtitle">{subtitle}</p>}
    </header>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const lower = status.toLowerCase();
  const tone =
    lower.includes('approved') || lower.includes('addressed') || lower.includes('verified')
      ? 'badge-success'
      : lower.includes('pending') || lower.includes('assessed') || lower.includes('suggested')
        ? 'badge-warning'
        : lower.includes('changes') || lower.includes('open') || lower.includes('review')
          ? 'badge-danger'
          : 'badge-neutral';
  return <span className={`badge ${tone}`}>{status}</span>;
}

export function Notice({
  tone = 'info',
  children,
}: {
  tone?: 'info' | 'success' | 'warning' | 'error';
  children: ReactNode;
}) {
  return (
    <div className={`notice notice-${tone}`} role={tone === 'error' ? 'alert' : 'status'}>
      {children}
    </div>
  );
}

export function AnimatedNumber({ value, decimals = 0, suffix = '' }: { value: number; decimals?: number; suffix?: string }) {
  const [display, setDisplay] = useState(value);

  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setDisplay(value);
      return;
    }
    let raf = 0;
    const start = performance.now();
    const duration = 360;
    const tick = (now: number) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(value * eased);
      if (progress < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]);

  return (
    <span className="num">
      {display.toFixed(decimals)}
      {suffix}
    </span>
  );
}

export function ProgressRing({ percent, size = 56 }: { percent: number; size?: number }) {
  const clamped = Math.max(0, Math.min(100, percent));
  const stroke = 5;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  return (
    <div className="ring-wrap" style={{ width: size, height: size }} aria-label={`${clamped.toFixed(0)}%`}>
      <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }} aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="var(--color-surface-subtle)" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--color-accent)"
          strokeWidth={stroke}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: 'stroke-dashoffset var(--duration-page) var(--ease-standard)' }}
        />
      </svg>
      <span className="ring-value">{Math.round(clamped)}%</span>
    </div>
  );
}

export function EmptyIllustration() {
  return (
    <svg width="48" height="48" viewBox="0 0 48 48" fill="none" aria-hidden="true">
      <rect x="8" y="10" width="32" height="28" rx="4" stroke="var(--color-border)" strokeWidth="2" />
      <line x1="15" y1="19" x2="33" y2="19" stroke="var(--color-text-muted)" strokeWidth="2" strokeLinecap="round" />
      <line x1="15" y1="25" x2="27" y2="25" stroke="var(--color-border)" strokeWidth="2" strokeLinecap="round" />
      <circle cx="34" cy="32" r="6" fill="var(--color-surface)" stroke="var(--color-accent)" strokeWidth="2" />
    </svg>
  );
}

export function ScoreBarChart({ items }: { items: { label: string; value: number }[] }) {
  return (
    <div className="chart-bars" role="img" aria-label="Score distribution chart">
      {items.map((item, idx) => {
        const clamped = Math.max(0, Math.min(100, item.value));
        return (
          <div key={idx} className="chart-col">
            <span className="num" style={{ fontSize: 'var(--text-caption)' }}>{clamped.toFixed(0)}%</span>
            <div className="chart-bar-track">
              <div
                className="chart-bar-fill"
                style={{
                  height: `${clamped}%`,
                  animationDelay: `${idx * 60}ms`,
                }}
              />
            </div>
            <span className="muted" style={{ fontSize: 'var(--text-caption)' }}>{item.label}</span>
          </div>
        );
      })}
    </div>
  );
}

export function ScrollProgress() {
  const [ratio, setRatio] = useState(0);

  useEffect(() => {
    let raf = 0;
    const update = () => {
      const doc = document.documentElement;
      const max = doc.scrollHeight - window.innerHeight;
      setRatio(max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0);
      raf = 0;
    };
    const onScroll = () => {
      if (!raf) raf = requestAnimationFrame(update);
    };
    update();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll, { passive: true });
    return () => {
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
      if (raf) cancelAnimationFrame(raf);
    };
  }, []);

  if (ratio <= 0) return null;
  return <div className="scroll-progress" style={{ transform: `scaleX(${ratio})` }} aria-hidden="true" />;
}

export function Reveal({ children, delay = 0 }: { children: ReactNode; delay?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setVisible(true);
      return;
    }
    const fallback = window.setTimeout(() => setVisible(true), 500);
    const io = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          setVisible(true);
          window.clearTimeout(fallback);
          io.disconnect();
        }
      },
      { threshold: 0.01, rootMargin: '0px 0px 80px 0px' },
    );
    io.observe(el);
    return () => {
      window.clearTimeout(fallback);
      io.disconnect();
    };
  }, []);

  return (
    <div ref={ref} className={`reveal ${visible ? 'is-visible' : ''}`} style={{ transitionDelay: `${delay}ms` }}>
      {children}
    </div>
  );
}

export function DataState<T>({
  loading,
  error,
  empty,
  emptyMessage = 'Nothing recorded yet.',
  data,
  children,
}: {
  loading: boolean;
  error: string | null;
  empty?: boolean;
  emptyMessage?: string;
  data?: T | null;
  children: (value: T) => ReactNode;
}) {
  if (loading) return <Notice tone="info">Loading...</Notice>;
  if (error) return <Notice tone="error">{error}</Notice>;
  if (empty || !data) {
    return (
      <div className="empty-state">
        <EmptyIllustration />
        <p className="muted" style={{ margin: 0 }}>{emptyMessage}</p>
      </div>
    );
  }
  return <>{children(data)}</>;
}
