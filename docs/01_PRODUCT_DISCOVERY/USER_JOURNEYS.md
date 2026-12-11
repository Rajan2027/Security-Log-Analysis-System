# USER JOURNEYS

**Phase:** 04 | **Status:** DRAFT [PROPOSED]. P0/P1 labels follow FEATURE_PRIORITY.md.

## J1 (P0): Upload and analyze a log (Asha / Vikram)
1. Sign in → Dashboard (empty state invites first upload).
2. Go to **Log Ingestion → Upload**. Choose file, log type (auth.log), source name, timezone, year.
3. Client-side checks (type, size) then server validation.
4. Processing: progress and status shown.
5. Result summary: lines read / parsed / failed / duplicates; link to failures; link to events; alerts generated count.
6. Go to Alerts or Events.
- **Failure paths:** wrong type, empty, too large, all lines malformed, server error → clear message, nothing partial stored silently.

## J2 (P0): Triage an alert (Vikram)
1. **Alerts** queue, sorted by severity then time.
2. Filter by severity/status/rule.
3. Open alert → detail: why it fired (rule, thresholds, window), triggering raw lines, source IP/user.
4. Acknowledge → In Progress → Resolve or mark False Positive. Each change recorded.
- **Failure paths:** no permission (Viewer), alert changed by someone else (conflict message).

## J3 (P0): Search events
1. **Events** page. Set time range, IP, username, host, severity, type, keyword.
2. Sort, paginate.
3. Open an event: normalized fields beside the raw line.
- **Empty state:** "No events match these filters" with a clear-filters action.

## J4 (P0): Review dashboard
1. Dashboard shows counts by severity, open alerts, recent alerts, top source IPs, top rules, ingestion history, all computed from stored data.
2. Click any figure → lands on the filtered Events/Alerts list that produced it (so every number is checkable).

## J5 (P1): Investigate around an alert (Vikram)
1. From alert detail, open **Investigate**: timeline of events for same IP/user/host before and after.
2. Add notes, pin evidence events.
3. Create or link an incident; set status; write resolution summary.

## J6 (P1): Administer (Meera)
1. **Admin → Users:** create, disable, change role.
2. **Admin → Rules:** enable/disable, change thresholds (audited).
3. **Admin → Audit log:** filter by actor, action, time.
4. **Logs → delete upload** with confirmation.

## J7 (P1): Export a report
1. Apply filters on Events or Alerts → **Export CSV**.
2. File matches the filtered stored data; sensitive fields masked.

## J8 (P0): First-run and sign-in
Sign in, failed-login messaging that does not reveal which field was wrong, lockout notice, session-expired return to the page you were on.
