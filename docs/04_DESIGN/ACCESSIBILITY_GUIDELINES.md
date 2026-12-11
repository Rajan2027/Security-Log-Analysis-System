# ACCESSIBILITY GUIDELINES

**Phase:** 06 | **Target:** WCAG 2.1 AA | **Status:** DRAFT. Nothing here is verified until tested in Phase 10.

## 1. Requirements
| Area | Rule |
|---|---|
| Colour | Text ≥ 4.5:1, large text/UI components ≥ 3:1; severity/status never by colour alone |
| Keyboard | Every function reachable by keyboard; logical tab order; no keyboard traps; table rows with actions reachable; visible focus ring (2 px, offset) |
| Skip link | "Skip to main content" first in tab order |
| Landmarks | `header`, `nav`, `main`, `aside` used; one `h1` per page; heading levels in order |
| Forms | Visible labels, required marked in text, errors linked with `aria-describedby`, error summary focus on submit failure |
| Tables | Real `<table>` markup, captions or accessible names, `scope` on headers, `aria-sort` |
| Dynamic updates | Upload progress and toasts use `aria-live` (polite; errors assertive) |
| Dialogs | Focus moved in, trapped, returned to trigger on close; Esc closes |
| Charts | Text summary or data-table alternative; do not rely on hover |
| Motion | Respect `prefers-reduced-motion`; no auto-playing animation |
| Zoom/reflow | Usable at 200% zoom and 320 px width without 2D scrolling (tables scroll inside containers) |
| Touch | Targets ≥ 24×24 CSS px minimum, 44 px preferred on mobile |
| Language | `lang` attribute set; plain wording |

## 2. Log content specifics
Raw log text may contain odd characters or very long lines. The viewer must wrap or scroll accessibly, announce nothing automatically, and never inject markup.

## 3. Verification plan (Phase 10)
Automated scan (axe or Lighthouse), keyboard-only walkthrough of J1 to J4, screen reader spot check, 200% zoom and 320 px check, colour-blind simulation of severity badges and charts. Results will be reported as executed only.
