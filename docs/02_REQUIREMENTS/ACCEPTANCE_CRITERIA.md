# ACCEPTANCE CRITERIA (P0)

**Phase:** 03 | **Status:** DRAFT [PROPOSED]. No criterion is "passed" until executed in Phase 10/11.

Format: Given / When / Then.

## AC-ING Ingestion
- **AC-ING-01** Given a valid auth.log, when an Analyst uploads it with timezone and year, then events are stored and a summary shows lines read, parsed, failed, duplicates.
- **AC-ING-02** Given an empty file, a file over the size limit, or a disallowed type, when uploaded, then it is rejected with a clear message and nothing is stored.
- **AC-ING-03** Given a file with some malformed lines, when uploaded, then valid lines are ingested, malformed lines are counted and viewable as failures, and ingestion does not crash.
- **AC-ING-04** Given the same file uploaded twice, then the second upload creates no duplicate events.
- **AC-ING-05** Given a filename like `../../x.log` or one containing script content, then the stored path is generated server-side and no file outside the upload directory is touched.
- **AC-ING-06** Given a log line containing `<script>` or control characters, then it is displayed inert (encoded) everywhere.

## AC-DET Detection
- **AC-DET-01** Given 5 failed logins from one IP inside 5 minutes, then R1 raises exactly one alert linking those 5 events.
- **AC-DET-02** Given 4 failures only, or 5 failures spread over more than the window, then no R1 alert is raised.
- **AC-DET-03** Given failures followed by a success from the same IP within the window, then R3 raises a High alert referencing the failures and the success.
- **AC-DET-04** Given detection run twice on the same data, then no duplicate alerts appear.
- **AC-DET-05** Every alert shows rule id, parameters, window and raw triggering lines.
- **AC-DET-06** Documented false-positive and false-negative scenarios exist for each rule and are covered by tests.

## AC-ALR Alerts
- **AC-ALR-01** An Analyst can move an alert New → Acknowledged → In Progress → Resolved; each change appears in alert history and the audit log.
- **AC-ALR-02** A Viewer cannot change alert status (server returns 403, UI hides controls).
- **AC-ALR-03** Alert filtering by severity, status, rule and text returns matching rows only, paginated.

## AC-SRCH Search
- **AC-SRCH-01** Combined filters (time + IP + severity) return exactly the matching stored events.
- **AC-SRCH-02** Sorting and pagination are consistent and do not skip or repeat rows.

## AC-DASH Dashboard
- **AC-DASH-01** With no data, the dashboard shows empty states, not zeros dressed up as insight or placeholder values.
- **AC-DASH-02** Each displayed figure equals a direct database count verified in tests.

## AC-AUTH Security and Access
- **AC-AUTH-01** Unauthenticated requests to protected endpoints return 401.
- **AC-AUTH-02** After repeated failed logins the account/IP is throttled and the event is audited.
- **AC-AUTH-03** Passwords never appear in logs, responses or the database in plain form.
- **AC-AUTH-04** SQL-injection and XSS probe strings in search fields and filenames cause no injection and no script execution.

## AC-UX Interface
- **AC-UX-01** Each page works at mobile, tablet, laptop and desktop widths without horizontal page scroll.
- **AC-UX-02** Core flows are operable by keyboard alone.
- **AC-UX-03** Loading, empty, error and success states exist for each data view.

## Test Data (to be created in Phase 08/09)
Sample auth.log fixtures: clean, brute-force, spray, success-after-failure, malformed, oversized, duplicate, injection strings. Generated from your own lab or synthetic data.

## Additions from Phase 07 (design review)
- **AC-ING-07** Given 8 identical failed-login lines within the same second in one file, when ingested, then all 8 events are stored (not collapsed), and re-uploading the file creates no additional events.
- **AC-ING-08** Given a log line whose username field contains text imitating another log field (e.g., a fake "from 10.0.0.1"), then the parsed source IP is the real one, not the forged one.
- **AC-RPT-01** Given an event field starting with `=`, `+`, `-` or `@`, when exported to CSV, then it is neutralized so spreadsheet software does not evaluate it.
- **AC-DET-07** Given a very large number of qualifying events, then alert creation is capped per upload and the UI shows that the cap was reached.
