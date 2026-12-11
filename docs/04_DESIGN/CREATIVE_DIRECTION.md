# CREATIVE DIRECTION

**Phase:** 05 | **Status:** DRAFT [PROPOSED], awaiting approval. No UI has been built; colours below are proposals checked by calculation only (not yet by on-screen review).

## 1. Direction in one sentence
**"Case file, not cockpit."** A calm, document-like investigation workspace: precise, dense where it must be, quiet everywhere else. It should feel like a well-kept analyst's notebook with a database behind it, not a movie hacker screen.

## 2. What the interface must communicate
Operational clarity, technical credibility, trust, a clear information hierarchy, and investigation efficiency (from the master prompt). Evidence is always one click from any claim.

## 3. Theme evaluation: light vs dark
| Factor | Light | Dark |
|---|---|---|
| Long monitoring sessions, dim SOC rooms | Fair | **Better** |
| Dense tables and log text readability | **Very good** | Good |
| Screenshots in reports, projector demos, printing, reviewer evaluation | **Better** | Fair |
| Severity colour distinction | Easier | Needs lighter tints (see below) |
| Build and QA cost | One theme | Second theme to test |

**Recommendation:** build with **design tokens for both themes from day one**; ship **light as the default** (project is academic: demos, screenshots, printed reports) and dark as a P1 option that follows `prefers-color-scheme` with a manual toggle. Both themes are checked for contrast. *Decision needed from you.*

## 4. Visual principles
1. **Hierarchy through typography and spacing, not decoration.** Borders and tone shifts over shadows and glows.
2. **Tables, timelines and split panels over card grids.** Cards only where content is genuinely self-contained (e.g., a single alert summary).
3. **Colour is reserved for meaning.** Neutral chrome; the accent marks interaction; severity colours mark severity only.
4. **Severity is never colour alone:** colour + text label + shape/icon.
5. **Sharp, small radii (2 to 4 px).** No pill-everything.
6. **Motion only to explain a change** (panel open, row update), short, and disabled under `prefers-reduced-motion`.
7. **Data honesty:** no decorative charts, no fake maps, no animated "attack" visuals. If there is no data, show an empty state.
8. **Mono for evidence.** Raw log lines, IPs, hashes and IDs use a monospace face so they can be read and compared exactly.

## 4b. Explicit anti-patterns (from the master prompt)
No purple-blue gradients, neon, glowing buttons, blanket glassmorphism, floating decorative elements, repetitive rounded-card grids, emoji navigation, decorative security graphics, or fabricated statistics.

## 5. Layout character
- Fixed left sidebar (≈220 px expanded, icon-only when collapsed), slim top bar with global search.
- Content width fluid; tables use sticky headers and a compact density option.
- Detail views: list on the left, detail panel on the right on wide screens (as in the IA).
- Generous whitespace only around headings and page chrome; data areas stay compact.

## 6. Signature elements (the "distinctive" part, all functional)
1. **Evidence strip:** under every alert, the raw log lines that triggered it, in mono with the matched tokens highlighted.
2. **Rule explanation block:** plain-language sentence + parameters ("5 failed logins, same IP, within 5 min") on every alert.
3. **Timeline rail:** vertical time axis with event ticks coloured by severity, used in investigation.
4. **Provenance chips:** each metric shows its source ("from 12,408 stored events") with a link to the filtered list.

## 7. Open questions
1. Default theme: light (recommended) or dark?
2. Do you want a product name beyond "Security Log Analysis System"? (see BRAND_GUIDELINES.md)
3. Any institution branding requirements (college colours or logo)?
