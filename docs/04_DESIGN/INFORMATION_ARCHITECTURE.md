# INFORMATION ARCHITECTURE

**Phase:** 04 | **Status:** DRAFT [PROPOSED]. Extra document added for this phase (not in the original documentation list).

## 1. Sitemap
```
Sign in
App shell (sidebar + top bar with global search)
├── Dashboard                       [P0]
├── Alerts                          [P0]
│   └── Alert detail (explanation, evidence, status, history)
├── Events                          [P0]
│   └── Event detail (normalized + raw)
├── Investigations                  [P1]
│   ├── Incident list
│   └── Incident workspace (timeline, notes, evidence)
├── Logs                            [P0 upload / P1 management]
│   ├── Upload
│   ├── Upload history and parse failures
│   └── Log sources                 [P1]
├── Reports / Export                [P1]
├── Detection Rules                 [P0 read / P1 edit]
│   └── Rule detail (logic, severity basis, known false positives/negatives)
└── Admin                           [Admin only]
    ├── Users and roles             [P1]
    ├── Audit log                   [P0]
    └── Settings                    [P2]
```

## 2. Navigation Model
- **Primary:** left sidebar, in analyst-workflow order: Dashboard, Alerts, Events, Investigations, Logs, Rules, Reports, Admin. Text labels with icons; no emoji. Items the role cannot use are hidden and also blocked server-side.
- **Top bar:** global search (event keyword, IP, username jump), current user menu, optional time-range context.
- **Contextual:** breadcrumbs on detail pages; "Investigate" from alert; "Back to list" preserves filters.
- **Mobile/tablet:** sidebar collapses to a drawer; tables become horizontally scrollable *inside their container*; detail pages stack panels.

## 3. Page Inventory and Role Access
| Page | Purpose | Admin | Analyst | Viewer | Pri |
|---|---|---|---|---|---|
| Sign in | Authenticate | ✔ | ✔ | ✔ | P0 |
| Dashboard | Situation overview | ✔ | ✔ | ✔ | P0 |
| Alerts (list/detail) | Triage | ✔ | ✔ (change status) | read only | P0 |
| Events (list/detail) | Search and inspect | ✔ | ✔ | ✔ | P0 |
| Log upload | Ingest | ✔ | ✔ | ✗ | P0 |
| Upload history / failures | Inspect parsing | ✔ | ✔ | read only | P0 |
| Rules (view) | Understand detection | ✔ | ✔ | ✔ | P0 |
| Rules (edit) | Tune thresholds | ✔ | ✗ | ✗ | P1 |
| Investigations | Case work | ✔ | ✔ | read only | P1 |
| Reports / export | CSV | ✔ | ✔ | ✔ (masked) | P1 |
| Users and roles | Administration | ✔ | ✗ | ✗ | P1 |
| Audit log | Accountability | ✔ | ✗ | ✗ | P0 |

## 4. Content Hierarchy per Key Page
**Dashboard:** (1) open alerts by severity, (2) recent alerts list, (3) events over time, (4) top source IPs and rules, (5) ingestion status. Every figure links to its filtered list.

**Alerts list:** filter bar → dense table (severity, rule, time, source IP/user, count, status, assignee). Selecting a row opens a split detail panel on wide screens, a full page on narrow ones.

**Alert detail:** summary (severity, rule, status) → *why it fired* (rule logic, parameters, window) → triggering events with raw lines → actions (status/assign) → history.

**Events list:** filter bar (time, IP, user, host, severity, type, source, keyword) → table → pagination.

**Event detail:** normalized fields beside raw line; related alerts; "events from same IP/user" links.

**Investigation workspace (P1):** timeline center, evidence/notes side panel, incident metadata header.

## 5. URL Structure (proposal)
`/login`, `/`, `/alerts`, `/alerts/:id`, `/events`, `/events/:id`, `/incidents`, `/incidents/:id`, `/logs/upload`, `/logs/history`, `/rules`, `/rules/:id`, `/reports`, `/admin/users`, `/admin/audit`. Filters live in query parameters so views are shareable and bookmarkable. Route-level role guards plus API enforcement.

## 6. Required UI States (every data view)
Loading, empty (with next action), error (with retry), success confirmation, permission-denied, and session-expired.

## 7. Terminology (consistent labels)
Event, Rule, Alert ("suspicious indicator"), Incident (analyst-confirmed), Log source, Upload. Never "attack detected" without confirmation.

## 8. Open Questions
1. Keep the **Viewer** role?
2. Is a separate **Logs → Log sources** page needed in P1, or can source name live on the upload?
3. Should global search be P0 (simple keyword/IP jump) or P1?
4. Prefer split-panel alert detail (desktop) as proposed, or full-page only?
