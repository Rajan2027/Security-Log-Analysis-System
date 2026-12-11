# COMPONENT GUIDELINES

**Phase:** 06 | **Status:** DRAFT [PROPOSED]. Components are specified, not built.

## 1. Inventory (P0 unless noted)
| Component | Variants / notes |
|---|---|
| Button | primary, secondary, tertiary (text), destructive; sizes md/sm; loading state; icon-only requires label |
| Text input, select, date-time range, checkbox, radio, file input | label always visible, helper text, error text tied via `aria-describedby` |
| **Severity badge** | Critical/High/Medium/Low/Info: tint + text + SVG shape; same component everywhere |
| **Status badge** | New, Acknowledged, In progress, Resolved, False positive; text + shape, no colour-only |
| **Data table** | sticky header, sortable columns (`aria-sort`), row selection, compact/comfortable, horizontal scroll inside its own container, server-side pagination, column text truncation with full value on detail |
| **Filter bar** | combined filters as removable chips; "Clear all"; state mirrored in URL query |
| **Log line viewer** | mono, line numbers, highlighted matched tokens, wrap toggle, copy button, content always HTML-encoded |
| **Event detail panel** | normalized fields list beside raw line |
| **Alert explanation block** | rule name, plain sentence, parameters, window |
| **Timeline rail** (P1) | vertical time axis, ticks coloured by severity, keyboard navigable |
| Charts | bar (severity), time series (events over time), ranked list/bar (top IPs, rules); built from real data only |
| Provenance chip | "from N stored events", links to filtered list |
| Upload dropzone | click/keyboard + drag; shows type/size limits; progress; result summary |
| Dialog / confirm | destructive actions name the object and consequence |
| Toast / inline alert | success, error, info; error alerts persist until dismissed |
| Empty state | one sentence + one action |
| Skeleton / loading | table skeleton; spinner only for short actions |
| Sidebar, top bar, breadcrumbs, tabs, pagination | standard patterns |
| Notes editor (P1) | plain text with author/time; no raw HTML |

## 2. Rules
1. **One component per job.** No page-local reinvention of badges, tables or filters.
2. **Every data component has the five states:** loading, empty, error, populated, permission-denied.
3. **Never render untrusted text as HTML.** Log content, usernames, filenames, notes are text nodes only.
4. **Large values:** long strings truncate visually but remain copyable; no layout breakage from long IPv6, usernames or messages.
5. **Destructive actions** require confirmation and are audited.
6. **Disabled controls** explain why (tooltip/helper), and role-restricted controls are hidden, not merely disabled, while the server still enforces access.
7. **Component size limit:** keep components small and composable; avoid monolithic page components.
8. **Charts** show axis labels, units and a text/table alternative.

## 3. Naming and structure
`Button`, `SeverityBadge`, `DataTable`, `FilterBar`, `LogLineViewer`, etc.; one folder per component with its states and tests documented. Final structure depends on the Phase 07 framework choice.
