# THREAT MODEL

**Phase:** 07 | **Status:** DRAFT [PROPOSED]. A design-time analysis; no threat is "mitigated" until implemented and tested. Method: asset and trust-boundary review with STRIDE-style categories.

## 1. Assets
Credentials and sessions; uploaded logs and parsed events (may contain usernames, IPs, hostnames, even secrets typed into username fields); detection integrity (rules, alerts); audit trail integrity; application availability.

## 2. Actors
Unauthenticated internet user; authenticated Viewer/Analyst/Admin acting beyond role; **malicious log content** (attacker controls text inside logs); compromised dependency; careless operator.

## 3. Trust boundaries
Browser → proxy/API; uploaded file → parser/worker; app → DB; app → filesystem; build/dependency supply chain. (See SYSTEM_ARCHITECTURE.md.)

## 4. Threat register
Likelihood/impact are qualitative estimates for planning, not measurements. Status for all: NOT STARTED (planned mitigation).

| ID | Threat (STRIDE) | Likelihood / Impact | Planned mitigation | Requirement | Verification |
|---|---|---|---|---|---|
| T-01 | **Malicious upload** (disguised file, binary, archive, oversized, polyglot) (T/D) | M / H | Size cap at proxy and app; extension + content sniff; text/UTF-8 validation (with safe fallback); no archive extraction; stored outside web root, random name, no execute bit; never executed | SR-UP-01..05 | Upload test suite incl. binaries, zip, large, empty |
| T-02 | **Path traversal** via filename (T/E) | M / H | Never use client filename for paths; generated names; resolved path checked inside upload dir | SR-UP-03 | Filename fuzz tests (`../`, null bytes, long names) |
| T-03 | **Stored XSS** through log text, usernames, filenames, notes (T/E) | H / H | Render as text nodes only; no raw HTML rendering; CSP; output encoding in exports | SR-WEB-01..02 | XSS payload fixtures in every field; CSP check |
| T-04 | **Log injection / log forging** (CR/LF, ANSI escapes, fake fields) (S/T/R) | H / M | Line-based parsing, control chars stripped/escaped for display; fields extracted with anchored patterns; raw preserved separately | SR-PAR-01..02 | Forged-line fixtures (e.g., username containing fake "from IP" text) |
| T-05 | **Parser DoS / ReDoS** (D) | M / M | Max line length, linear-time regexes or tested bounded patterns, per-job time/memory limits, worker isolated | SR-PAR-03 | Pathological-input tests with timing |
| T-06 | **CSV/formula injection** in exports (T/E) | M / M | Neutralize cells beginning `= + - @` (and tab/CR); masked fields | SR-RPT-01 | Export tests with payload cells |
| T-07 | **SQL injection** via filters/sort (T/E) | M / H | ORM/parameterized queries only; allow-listed sort/filter fields; validate types | SR-DB-01 | Injection probe tests; code review for raw SQL |
| T-08 | **CSRF** on state changes (T) | M / M | CSRF tokens, SameSite cookies, Origin checks | SR-AUTH-05 | Cross-origin request tests |
| T-09 | **Session hijack/fixation** (S) | M / H | HttpOnly+Secure+SameSite cookies, rotate on login, idle/absolute timeout, logout invalidates server-side | SR-AUTH-03..04 | Session tests; cookie flag check |
| T-10 | **Credential brute force / user enumeration** (S) | H / H | Argon2id, throttling + lockout, generic errors, audit failed logins | SR-AUTH-01..02 | Throttle tests; response parity tests |
| T-11 | **Broken access control / IDOR** (E/I) | M / H | Deny by default; server-side role checks on every endpoint; object-level checks; Viewer read-only | SR-AC-01..03 | Role × endpoint matrix test (ACCESS_CONTROL_MATRIX.md) |
| T-12 | **Privilege escalation** (role change, mass assignment) (E) | L-M / H | Only Admin changes roles; serializers whitelist fields; cannot demote last admin | SR-AC-04 | Negative tests |
| T-13 | **Audit tampering / repudiation** (R) | M / M | Append-only DB permissions; audit of security-relevant actions; (P2) hash chaining | SR-AUD-01..02 | DB permission test; completeness checklist |
| T-14 | **Sensitive data disclosure** (I) (secrets in logs, verbose errors, exports) | M / H | Masking of secret-like patterns; generic errors; no secrets in app logs; export masking; access by role | SR-PRV-01..03 | Fixtures with fake secrets; error-path review |
| T-15 | **API abuse / resource exhaustion** (D) | M / M | Rate limits, page-size caps, query timeouts, max concurrent jobs, per-upload alert cap | SR-API-01..03 | Load/limit tests |
| T-16 | **Vulnerable or malicious dependencies** (supply chain) (T/E) | M / H | Lockfiles, minimal dependencies, review before adding, audit tools in CI, prefer well-maintained packages, pin versions and test upgrades | SR-DEP-01..03 | Audit reports; dependency list review |
| T-17 | **Misconfiguration** (debug on, default creds, permissive CORS, exposed DB port, missing headers) (I/E) | H / H | Secure-by-default config, env-based secrets, config check script, DB not published, security headers | SR-CFG-01..04 | Config audit checklist (Phase 11) |
| T-18 | **Detection evasion / poisoning** (attacker-shaped log content to hide or spoof activity; alert flooding) (S/T/D) | M / M | Anchored parsing; document known false negatives; alert caps and grouping; timestamp sanity checks; never trust claims inside message text | SR-DET-01..03 | Evasion/forging fixtures; limitation notes per rule |
| T-19 | **Backup/retention exposure** (I) | L-M / H | Encrypted, access-restricted backups; retention policy; deletion removes originals | SR-PRV-04..05 | Procedure review |
| T-20 | **Container/secret hygiene** (I/E) | M / M | Non-root containers, no secrets in images, minimal base images, `.env` excluded from VCS | SR-CFG-05 | Image/repo scan |

## 5. Key abuse cases to test
1. Upload a file named `../../app/settings.py.log` containing shell commands. 2. A log line whose username is `<script>…</script>`. 3. 10,000-character single line. 4. Same file twice. 5. Viewer calls the alert-status endpoint directly. 6. Search `q=' OR 1=1 --`. 7. Export containing `=HYPERLINK(...)` cell. 8. Login brute force with enumerated usernames.

## 6. Out of scope / residual risk (honest)
Compromise of the host OS; insider with DB superuser; sophisticated attackers evading rule-based detection (documented false negatives); zero-days in dependencies. Residual risks will be re-assessed in the Phase 11 audit.


## 7. Implementation status after M3 (6 Dec 2026)
Only items with executed evidence are marked. Everything else remains NOT STARTED or partial.
| Threat | Status | Evidence |
|---|---|---|
| T-01 Malicious upload | **Implemented, verified** for text logs: name and content checks, size at three layers, private storage, never executed. Gaps: no virus scanning (out of scope); content that is plain text but not a log is parsed as data and mostly fails visibly | Endpoint tests; end-to-end run; mutation checks |
| T-02 Path traversal | **Implemented, verified**: client name never reaches a path; random stored names; stored-name format re-checked before every read | Tests with `../` and `\` names; tampered stored-name test; end-to-end run |
| T-03 Stored XSS | Partial: log text, file names and failure lines are rendered as plain text and tested; CSP is in place; events are not displayed yet (M4) | Frontend tests; header checks |
| T-04 Log injection | **Implemented, verified** in the parser (M2) and displayed as escaped text | M2 tests |
| T-05 Parser DoS | **Implemented, verified** for the parser (M2) plus 8 KiB line cap and 10 MiB file cap | M2 timing tests; benchmark |
| T-10, T-11 Auth and access control | Verified for the upload endpoints (viewer 403, anonymous 401) | RBAC matrix; end-to-end run |
| T-15 API abuse | Partial: upload rate limit, size caps, page-size cap; no query timeouts yet | Throttle test |
| T-13 Audit tampering | Verified in M1; uploads and completions are audited | Tests; end-to-end run |
