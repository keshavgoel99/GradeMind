---
name: GradeMind Design System
version: 2.0.0
sources:
  - appledesign.md
  - minimaxdesign.md
  - wisedesign.md
  - ubereatsdesign.md
  - spotifydesign.md
---

# GradeMind — Neo-Editorial Studio Design Blueprint

## 1. Visual Direction
A bold, funky, high-contrast **Neo-Editorial Studio** aesthetic that fuses five design contracts:
- **Apple + Minimax**: Paper off-white canvas (`#F4F4F2`), crisp elevated surfaces (`#FAFAF9`), 3% SVG paper grain, `Outfit` + `DM Sans` + tabular monospace numerals.
- **Wise**: Oversized heavyweight (`800` weight, tight `0.95` leading) display typography, vibrant **Electric Lime (`#9fe870`)** paired with **Deep Forest (`#163300`)** ink, and `9999px` pill CTAs.
- **Uber Eats**: **Warm Amber (`#e2a257`)** highlight cards with black ink (`#17181A`) and crisp tactile borders (`2px solid #17181A`) + offset hard shadow (`4px 4px 0 #17181A`) on featured bento tiles.
- **Spotify**: Nocturnal dark studio bands (`#121212` / `#181e25`) with subtle `#292929` inner borders and kinetic `cubic-bezier(0.3, 0, 0, 1)` motion.

**Strictly Banned:** Gradients, glassmorphism, neon glow, emojis in UI chrome, cheap meta-labels (`SECTION 01`, `01/02`), `transition: all`, and `scale(0)` entrances.

---

## 2. Design Tokens (`frontend/src/styles/design-tokens.css`)

### Color System (WCAG AA/AAA Verified)
| Token | Value | Source | Contrast / Role |
|---|---|---|---|
| `--bg` | `#F4F4F2` | Paper Theme | Primary page canvas + 3% SVG grain |
| `--surface` | `#FAFAF9` | Paper Theme | Cards, inputs, sidebar |
| `--surface-2` | `#ECECEA` | Paper Theme | Subtle fills, table headers, hover |
| `--border` | `#DEDEDB` | Paper Theme | Hairline dividers |
| `--ink-border` | `#17181A` | Uber Eats / Wise | Crisp 2px tactile borders on featured bento/CTAs |
| `--text` | `#17181A` | Apple / Uber Eats | Primary ink (~16.2:1 on `#F4F4F2`) |
| `--text-muted` | `#6B6C70` | Paper Theme | Secondary captions (~4.78:1 on `#F4F4F2`) |
| `--color-surface-dark` | `#121212` | Spotify | Nocturnal dark studio hero & feature band |
| `--color-lime` | `#9fe870` | Wise | Electric Lime primary CTA & featured bento fill |
| `--color-forest` | `#163300` | Wise | Deep Forest ink on Electric Lime (~10.8:1, AAA) |
| `--color-amber` | `#e2a257` | Uber Eats | Warm Amber secondary bento fill (with `#17181A` ink, ~9.1:1) |
| `--color-accent` | `#0066cc` | Apple | Action Blue for links, active nav, charts, focus rings |

### Typography
- **Display:** `'Outfit'` (`weight: 800`, `line-height: 0.95`, `letter-spacing: -0.035em`)
- **Body:** `'DM Sans'` (`weight: 400–600`, `line-height: 1.5`)
- **Numerals / Grades:** `ui-monospace` with `font-variant-numeric: tabular-nums`

### Motion & Layout Architecture (AIDA + Gapless Bento)
- **Hero:** Wide 2-line Display H1 on `#121212` dark studio canvas with Electric Lime `#9fe870` pill CTA + secondary outline CTA.
- **Gapless Bento Grid:** `grid-auto-flow: dense` 4-column interlocking grid (zero dead cells) combining live metrics, `ProgressRing`, Electric Lime semantic card, Warm Amber NLI card, and Dark Studio governance card.
- **Kinetic Showcase:** CSS/GSAP infinite marquee ticker + interactive horizontal accordion for the 4 assessment stages.
- **Motion Rules:** `transform` & `opacity` only, `150ms–500ms`, GSAP `ScrollTrigger` with `gsap.matchMedia()` for `prefers-reduced-motion: reduce`.
