# DESIGN SYSTEM

**Phase:** 06 | **Status:** DRAFT [PROPOSED]. Values are proposals; contrast ratios computed, not yet reviewed on a running UI.
**Assumptions pending your confirmation:** light default theme, IBM Plex Sans/Mono, name "Security Log Analysis System".

## 1. Token architecture
Three layers so themes and rebrands are one-file changes:
1. **Primitive** (raw values) → 2. **Semantic** (`--color-text`, `--color-surface`, `--color-sev-high`) → 3. **Component** (`--table-row-hover`). Components use only semantic/component tokens, never hex.

## 2. Colour tokens (extends BRAND_GUIDELINES.md)
Added in this phase:
| Token | Light | Dark | Purpose | Contrast |
|---|---|---|---|---|
| `--control-border` | #7A8087 | #6B737B | Input/button outlines | 3.99 / 3.41 vs surface (≥ 3:1 ✔) |
| `--divider` | #D9D6CF | #2E343A | Decorative lines only | n/a |
| `--row-hover` | #ECEAE4 | #232A30 | Table hover/selection | decorative |
| `--focus-ring` | #0B6B63 | #4DB6AC | 2 px outline + 2 px offset | 6.37 / 6.71 |
| Severity badge tint (light) | Critical #FDEBE9, High #FDEFE0, Medium #FBF1D3, Low #E6EFF7, Info #ECEDEE | dark tints TBD in build | Badge background | text on tint 5.71 / 4.81 / 4.91 / 5.78 / 5.34 (≥ 4.5 ✔) |
Status colours (success/error) reuse the accent and Critical tokens plus icons; no extra hues.

## 3. Typography tokens
`--font-ui` Plex Sans; `--font-mono` Plex Mono. Scale: `xs 12`, `sm 13`, `base 14` (dense UI default), `md 16` (prose), `lg 20`, `xl 24`, `2xl 32`. Weights 400/600. Headings: page title 24/600, section 16/600, table header 12/600 uppercase-free (sentence case). Mono 12.5.

## 4. Spacing, grid, density
4 px base: 4, 8, 12, 16, 24, 32, 48. Page padding 24 (desktop), 16 (mobile). Table row height: **comfortable 40, compact 32** (user toggle).
**Breakpoints:** mobile < 640, tablet 640 to 1023, laptop 1024 to 1439, desktop ≥ 1440.

## 5. Shape, elevation, motion
Radius 2 (inputs, badges) / 4 (panels, dialogs). Shadows: none except menus and dialogs (one subtle). Motion: 120 to 180 ms opacity/transform only, for panel open and toast; all disabled under `prefers-reduced-motion`.

## 6. Layout templates
1. **App shell:** sidebar + top bar + content.
2. **List page:** page title → filter bar → table → pagination.
3. **List + detail split:** table (left) and detail panel (right ≥ 1024 px; full page below).
4. **Detail page:** header summary → content sections → history.
5. **Form page:** single column, max 640 px.
6. **Auth page:** centered form, no shell.

## 7. Iconography
Outline 1.5 px stroke, 16/20 px; always paired with visible text in navigation; icon-only buttons need an accessible name and tooltip.

## 8. Dark-theme rule
Dark is built by swapping semantic tokens only; any component needing a theme-specific override is a bug in the token set.
