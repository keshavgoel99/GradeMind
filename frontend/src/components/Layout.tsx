import { useEffect, useState, type ReactNode } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { ScrollProgress } from './UI';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard' },
  { to: '/exams/new', label: 'Create Exam' },
  { to: '/rubrics', label: 'Rubric Builder' },
  { to: '/rubric-review', label: 'Rubric Review' },
  { to: '/submissions', label: 'Answer Submission' },
  { to: '/assess', label: 'AI Assessment' },
  { to: '/review', label: 'Teacher Review' },
  { to: '/history', label: 'Assessment History' },
  { to: '/analytics', label: 'Analytics' },
];

export function Layout({ children }: { children: ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, [pathname]);

  return (
    <div className="app-shell">
      <ScrollProgress />
      <div className="mobile-bar">
        <NavLink to="/" className="brand-mark" onClick={() => setMenuOpen(false)}>
          <span className="brand-dot" aria-hidden="true" />
          GradeMind
        </NavLink>
        <button
          type="button"
          className="btn btn-secondary"
          aria-expanded={menuOpen}
          aria-controls="primary-nav"
          onClick={() => setMenuOpen((prev) => !prev)}
        >
          {menuOpen ? 'Close' : 'Menu'}
        </button>
      </div>

      <aside id="primary-nav" className={`sidebar ${menuOpen ? 'is-open' : ''}`} aria-label="Primary Navigation">
        <NavLink to="/" className="brand-mark" onClick={() => setMenuOpen(false)}>
          <span className="brand-dot" aria-hidden="true" />
          GradeMind
        </NavLink>
        <nav className="nav-list">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) => `nav-link ${isActive ? 'is-active' : ''}`}
              onClick={() => setMenuOpen(false)}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <main className="main-area">
        <div className="page-container">{children}</div>
      </main>
    </div>
  );
}
