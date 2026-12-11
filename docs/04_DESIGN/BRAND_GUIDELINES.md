# BRAND GUIDELINES

**Phase:** 05 | **Status:** DRAFT [PROPOSED]. Hex values are proposals; contrast ratios were computed (WCAG 2.x formula) but the palette has not yet been reviewed on real screens.

## 1. Brand attributes
Precise, calm, transparent, rigorous, honest. **Voice:** plain and factual. Say "suspicious indicator", not "attack detected". Say what is known and how it was derived. No hype, no fear language.

## 2. Name and mark
- **Working name:** Security Log Analysis System (sufficient for an academic project).
- **Optional short names to consider** (none searched for trademark or domain conflicts; verify before using any): *LogLedger*, *Evidentia*, *Tracelight*. Avoid shield, padlock, skull and circuit clichés.
- **Mark concept (optional):** a plain wordmark; if a symbol is wanted, a simple abstract of ruled log lines with one highlighted line. Do not commission artwork until the name is chosen.

## 3. Colour tokens
### Light theme (default)
| Token | Hex | Use |
|---|---|---|
| `--bg` | #F6F5F2 | App background (warm neutral) |
| `--surface` | #FFFFFF | Panels, tables |
| `--ink` | #1C1F23 | Primary text |
| `--ink-muted` | #5B6168 | Secondary text |
| `--border` | #D9D6CF | Dividers (decorative only) |
| `--accent` | #0B6B63 | Links, primary buttons, focus |
| `--sev-critical` | #B42318 | Critical |
| `--sev-high` | #B54708 | High |
| `--sev-medium` | #8A6100 | Medium |
| `--sev-low` | #2F5F8A | Low |
| `--sev-info` | #5B6168 | Informational |

### Dark theme (P1 option)
| Token | Hex |
|---|---|
| `--bg` | #14171A |
| `--surface` | #1C2024 |
| `--ink` | #E7E9EB |
| `--ink-muted` | #9AA1A9 |
| `--border` | #2E343A |
| `--accent` | #4DB6AC |
| `--sev-critical` | #FF8A80 |
| `--sev-high` | #FFB066 |
| `--sev-medium` | #E8C260 |
| `--sev-low` | #7FB2E5 |
| `--sev-info` | #9AA1A9 |

### Computed contrast (text colour on `--surface`; ratio:1, WCAG AA text needs ≥ 4.5)
| Pair | Light | Dark |
|---|---|---|
| ink | 16.54 | 13.46 |
| ink-muted | 6.26 | 6.28 |
| accent | 6.37 | 6.71 |
| critical | 6.57 | 7.18 |
| high | 5.43 | 9.09 |
| medium | 5.54 | 9.61 |
| low | 6.72 | 7.34 |
| info | 6.26 | 6.28 |

Also: white text on light accent button 6.37; dark `--bg` text on dark accent button 7.37.
**Caveat:** `--border` is only ~1.3 to 1.5:1 against surfaces, fine for decorative dividers but **not** for input or control outlines. Controls need a separate stronger border token (≥ 3:1) to be defined in the design system (Phase 06).

### Colour rules
- One accent only. Severity colours appear only on severity badges, timeline ticks and chart series for severity.
- Badge = coloured text/outline + label + icon shape (e.g., Critical ◆, High ▲, Medium ■, Low ●, Info ○ drawn as SVG, not text glyphs).
- Charts: severity ordering fixed (Critical → Info); non-severity series use neutral tints plus the accent. Colour-blind safety to be tested in Phase 10.

## 4. Typography [PROPOSED]
| Role | Face | Notes |
|---|---|---|
| UI and headings | **IBM Plex Sans** | Technical, readable, open license (SIL OFL) |
| Logs, IPs, IDs, hashes | **IBM Plex Mono** | Same family, consistent metrics |
| Fallbacks | system-ui, Segoe UI, Roboto, sans-serif / ui-monospace, Consolas, monospace |
- Self-host the fonts (no third-party requests; works offline and avoids leaking user IPs to a font CDN).
- Scale (base 16 px): 12 / 13 / 14 / 16 / 20 / 24 / 32. Table text 13 to 14 px; log text 12.5 to 13 px mono. Line-height 1.4 to 1.6. Max two weights in use (400/600).
- Alternatives considered: Inter (very common, reads as generic), JetBrains Mono (good, heavier). Final choice open.

## 5. Spacing, shape, elevation
4 px base grid (4, 8, 12, 16, 24, 32, 48). Radius 2 to 4 px. Elevation: borders by default; a single subtle shadow only for menus and dialogs.

## 6. Iconography
One consistent stroke-icon set (outline, 1.5 px), used with text labels in navigation. Candidate: Lucide (ISC license); verify license at build time. No emoji.

## 7. Imagery
No stock photos, no abstract cyber art. Empty states use simple line diagrams or text with a clear next action.

## 8. Content style
Sentence case, active voice, specific numbers with provenance. Errors say what happened and what to do next. Never expose internals, secrets or stack traces to the user.

## 9. Decisions needed
Default theme, final fonts, product name, optional institution branding.
