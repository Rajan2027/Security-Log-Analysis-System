# WIREFRAMES (low-fidelity, text)

**Phase:** 06 | **Status:** DRAFT [PROPOSED]. These are structural sketches, not visual designs. Data shown is placeholder to illustrate layout only; the real UI will show stored data or empty states.

## W1. App shell (desktop ≥ 1024)
```
+------------+----------------------------------------------------+
| LOGO/NAME  | [ Global search: IP, user, keyword ]   Theme  User |
|------------|----------------------------------------------------|
| Dashboard  |  Page title                       [primary action] |
| Alerts     |  --------------------------------------------------|
| Events     |                                                    |
| Investig.  |                 Page content                       |
| Logs       |                                                    |
| Rules      |                                                    |
| Reports    |                                                    |
| Admin      |                                                    |
+------------+----------------------------------------------------+
```
Mobile: top bar with menu button; sidebar becomes a drawer.

## W2. Dashboard
```
Time range: [Last 24h v]   Data as of: <last ingestion time>
+--------------------------+----------------------------------+
| Open alerts by severity  | Events over time (chart)         |
| Crit  High  Med  Low  Inf| [bar/time series + text summary] |
+--------------------------+----------------------------------+
| Recent alerts (table, 5-8 rows)  | Top source IPs (ranked)   |
|                                  | Top triggered rules       |
+----------------------------------+---------------------------+
| Ingestion history (last uploads: file, time, parsed/failed)  |
+--------------------------------------------------------------+
Empty state: "No logs yet. Upload a log to begin." [Upload log]
Each figure has a provenance chip linking to its filtered list.
```

## W3. Alerts (list + detail split)
```
[Severity v][Status v][Rule v][Search........]  chips: x High  x New
+--------------------------------------+-----------------------+
| Sev | Rule | Time | IP/User | St.    | ALERT DETAIL          |
|-----|------|------|---------|--------| Severity / Status     |
| ... rows (selected row highlighted)  | Why it fired (rule +  |
|                                      |  parameters + window) |
|                                      | Evidence strip (raw)  |
|                                      | Actions: [Acknowledge]|
|                                      |  [Assign] [Resolve]   |
|                                      | History               |
+--------------------------------------+-----------------------+
<Prev  Page 1 of N  Next>        Narrow screens: detail = full page
```

## W4. Events list and detail
```
[Time range][IP][User][Host][Severity][Type][Source][Keyword] [Clear]
+-----------------------------------------------------------------+
| Time (UTC) | Sev | Type | Host | User | Source IP | Message      |
| ... rows ...                                                    |
+-----------------------------------------------------------------+
Row click -> side panel:
 | Normalized fields (key: value) | Raw line (mono, copy) |
 | Related alerts | Events from same IP | Events from same user  |
```

## W5. Log upload
```
Upload a log
 Log type [auth.log v]  Source name [........]
 Timezone [UTC v]       Year [2026]  (needed: auth.log has no year)
 +--------------------------------------------+
 |  Drop file here or [Choose file]           |
 |  .log or .txt, max <size> MB               |
 +--------------------------------------------+
 [Upload and analyze]
After processing:
 Lines read | Parsed | Failed (view) | Duplicates | Alerts created
```

## W6. Alert investigation (P1)
```
Incident header: title, status, assignee, linked alerts
+----------------------+--------------------------------------+
| Timeline rail        | Evidence and notes                   |
| time ticks by sev.   | pinned events, notes (author, time)  |
| (events for IP/user) | [Add note]  [Resolve with summary]   |
+----------------------+--------------------------------------+
```

## W7. Rules
```
Rules table: name | severity | status | last fired | [view]
Rule detail: description, logic, parameters, severity basis,
             known false positives, known false negatives, version
Admin only (P1): enable/disable, edit thresholds (audited)
```

## W8. Admin: Audit log
```
[Actor][Action][Time range]  table: time | actor | action | object | IP
Append-only; no edit/delete controls.
```

## Responsive notes
Tables scroll inside their container; filter bar collapses into a "Filters" button on mobile; split panel becomes full page.
