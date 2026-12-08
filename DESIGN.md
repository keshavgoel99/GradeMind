---
name: GradeMind Design System
version: 1.0.0
sources:
  - appledesign.md
  - minimaxdesign.md
---

# GradeMind — Design System & Frontend Blueprint

## 1. Visual Direction
Minimalist, editorial, and high-trust academic assessment interface. Vast whitespace, crisp typography, and a single chromatic accent (`#0066cc`) ensure student answers, rubric criteria, and AI evidence remain the focal point.

**Forbidden:** Gradients, glassmorphism (`backdrop-filter`), neon glows, emojis in UI chrome, decorative card-grid AI slop, `transition: all`, and `scale(0)` entrances.

---

## 2. Design Tokens (`frontend/src/styles/design-tokens.css`)

### Colors
| Token | Value | Source | Role |
|---|---|---|---|
| `--color-bg` | `#ffffff` | Apple / Minimax | Primary page canvas |
| `--color-surface` | `#f5f5f7` | Apple | Elevated panels, secondary surfaces |
| `--color-surface-subtle` | `#f5f5f5` | Minimax | Input backgrounds, table headers |
| `--color-surface-dark` | `#181e25` | Minimax | Editorial summary band (high-contrast dark) |
| `--color-text` | `#1d1d1f` | Apple | Primary body & heading ink (~16.8:1 on white) |
| `--color-text-muted` | `#666666` | Minimax | Secondary labels, captions (~5.74:1 on white, WCAG AA) |
| `--color-border` | `#e9e9e9` | Minimax | Hairline structural dividers & card borders |
| `--color-accent` | `#0066cc` | Apple | Primary CTAs, active nav indicator, focus rings (5.56:1 with white text) |
| `--color-accent-hover` | `#0052a3` | Derived | Hover state for primary CTA |
| `--color-on-accent` | `#ffffff` | Apple | Text on accent buttons |
| `--color-success` | `#166534` | Semantic | Approved / matched status text |
| `--color-success-bg` | `#f0fdf4` | Semantic | Approved / matched badge surface |
| `--color-warning` | `#854d0e` | Semantic | Pending / partial / review-required text |
| `--color-warning-bg` | `#fefce8` | Semantic | Pending / partial badge surface |
| `--color-danger` | `#991b1b` | Semantic | Error / missing / contradiction text |
| `--color-danger-bg` | `#fef2f2` | Semantic | Error / missing badge surface |

### Typography
- **Display Font:** `'Outfit', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif` (Minimax)
- **Body Font:** `'DM Sans', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif` (Minimax)
- **Scale:**
  - `--text-display`: `clamp(2rem, 3.5vw, 3rem)` (`font-weight: 600`, `line-height: 1.1`, `letter-spacing: -0.02em`)
  - `--text-heading`: `1.75rem` / `28px` (`font-weight: 500`, `line-height: 1.2`)
  - `--text-subheading`: `1.125rem` / `18px` (`font-weight: 500`, `line-height: 1.4`)
  - `--text-body`: `0.875rem` / `14px` (`font-weight: 400`, `line-height: 1.5`) — inputs use `16px` on mobile (`< 736px`) to prevent iOS auto-zoom
  - `--text-caption`: `0.75rem` / `12px` (`font-weight: 500`, `line-height: 1.33`)

### Spacing (4px base unit)
`--space-1: 4px`, `--space-2: 8px`, `--space-3: 12px`, `--space-4: 16px`, `--space-5: 20px`, `--space-6: 24px`, `--space-8: 32px`, `--space-10: 40px`, `--space-15: 60px`

### Radii & Shadows
- `--radius-sm: 5px` (inputs, buttons)
- `--radius-md: 8px` (cards, panels)
- `--radius-lg: 12px` (modals, major containers)
- `--radius-pill: 9999px` (status pills)
- `--shadow-card: 0 0 22.576px rgba(0, 0, 0, 0.08)`
- `--shadow-elevated: 0 -4px 24px rgba(0, 0, 0, 0.1)`

### Motion (Transform & Opacity Only)
- `--duration-fast: 150ms` — Button hover/press (`scale(0.98)`), focus transitions
- `--duration-base: 200ms` — Accordion/panel reveals, tab indicator
- `--duration-page: 500ms` — Route crossfade + `translateY(8px)` → `0`
- `--ease-standard: cubic-bezier(0.4, 0, 0.2, 1)`
- **Signature Landing Moment:** Dashboard editorial summary band fades + rises (`translateY(12px)` → `0`, `500ms`) once on initial mount.
- **Reduced Motion:** `@media (prefers-reduced-motion: reduce)` forces all transition/animation durations to `0.01ms`.

---

## 3. Information Architecture & Routes
1. `/` — **Dashboard**: Editorial summary metrics (`Total Exams`, `Assessments`, `Pending Reviews`) + recent exams list.
2. `/exams/new` — **Create Exam**: Exam metadata form (`Individual` vs `Collaborative` mode, required approvals).
3. `/rubrics` — **Rubric Builder**: Question creation/editing, criterion allocation with live mark budget, reference answers.
4. `/rubric-review` — **Rubric Review**: Collaborative approval progress, criteria inspection, open/addressed change requests, teacher review submission.
5. `/submissions` — **Answer Submission**: Student answer submission form + submitted answers list.
6. `/assess` — **AI Assessment**: Run `assess_answer()`, view criterion scores, matched/partial/missing concepts, reference coverage, misconceptions/contradictions, supporting evidence.
7. `/review` — **Teacher Review**: Inspect pending assessments, adjust per-criterion marks, add feedback, approve & finalize.
8. `/history` — **Assessment History**: Compare AI-suggested vs teacher-final marks and criterion evidence.
9. `/analytics` — **Analytics**: Institutional summary, exam overview table, score distribution bar chart, criterion performance table.

---

## 4. Accessibility & Responsive Rules
- Mobile-first layout (`< 736px` collapsible top nav drawer, `>= 736px` clean left rail `240px` + `max-width: 1040px` reading canvas).
- Minimum `44px` touch target height on all buttons and nav items.
- Visible `2px solid var(--color-accent)` focus-visible ring with `2px` offset.
- Color is never the sole indicator: all status badges pair color with text labels.
