# CHANGELOG

Format: date, phase/milestone, what changed, evidence. Evidence is recorded only for things actually executed.

## 2026-12-02: Planning phases (documentation only)
- Phase 01: PROJECT_OVERVIEW created.
- Phase 02: MARKET_RESEARCH, COMPETITOR_ANALYSIS, DIFFERENTIATION_STRATEGY created.
- Phase 03: SRS, FUNCTIONAL/NON_FUNCTIONAL requirements, FEATURE_PRIORITY, ACCEPTANCE_CRITERIA created.
- Phase 04: TARGET_USERS, USER_PERSONAS, USER_JOURNEYS, INFORMATION_ARCHITECTURE created.
- Phase 05: CREATIVE_DIRECTION, BRAND_GUIDELINES created (contrast ratios computed by script).
- Phase 06: DESIGN_SYSTEM, COMPONENT_GUIDELINES, ACCESSIBILITY_GUIDELINES, WIREFRAMES created.
- Phase 07: architecture, database, API, threat model, security and privacy documents; DECISION_LOG started; four acceptance criteria added (AC-ING-07, AC-ING-08, AC-RPT-01, AC-DET-07).
- Phase 08: DEVELOPMENT_ROADMAP, TASK_TRACKER created; sandbox capabilities inspected (Python 3.12.3, Node 22; no Docker, no PostgreSQL, no browser).
- **Code written: none. Tests executed: none. Features verified: none.**

## 2026-12-02: M0 Foundation (code written)
**Scope delivered (all new files):** `backend/` Django 5.2 LTS + DRF skeleton (settings split dev/prod/test, deny-by-default API, Argon2 only, 12-char password minimum, security-header middleware, liveness endpoint, no admin site, no templates); `frontend/` React + TypeScript + Vite shell (skip link, landmarks, design tokens light/dark, self-hosted IBM Plex via npm packages, lint rule forbidding raw HTML rendering); Dockerfiles, `docker-compose.yml` (db, app, web), `docker-compose.dev.yml`, nginx config with CSP and headers, `.env.example` (no secrets), CI workflow, README. The `docs/` folder holds a copy of the planning documents.

**Pinned versions:** Django 5.2.19, djangorestframework 3.18.3, argon2-cffi 25.1.0, gunicorn 27.0.1, psycopg 3.3.9; React 19.3.1, react-router-dom 7.18.7, @tanstack/react-query 5.108.4, Vite 8.4.1, TypeScript 6.0.3, Vitest 5.1.2, ESLint 10.16.0, Prettier 3.10.1 (full list in `requirements*.txt` and `package.json`). Django 5.2 is the LTS line; per the Django project's published schedule it receives security fixes only (until April 2028), and Django 6.2 LTS is planned for April 2027.

**Evidence (commands actually executed in the build sandbox, Python 3.12.3 / Node 22):**
| Check | Result |
|---|---|
| `ruff check .` and `ruff format --check .` (backend) | All checks passed; 17 files formatted |
| `python manage.py check` | No issues |
| `pytest -q` (backend) | **14 passed** |
| `pip-audit -r requirements.txt` | No known vulnerabilities found |
| `eslint .`, `tsc --noEmit`, `prettier --check .` (frontend) | All pass |
| `vitest run` (frontend) | **8 passed** |
| `npm run build` | Built successfully |
| `npm audit` | 0 vulnerabilities |
| Mutation check on the token test (injected a raw hex colour) | Test failed as intended; restored; passes |
| YAML parse of compose and CI files | Parses (syntax only) |

**Issues found and fixed during M0:**
1. A shell brace-expansion mistake created misnamed folders and wrote backend files in the wrong directory; detected, files moved into place, stray folder removed.
2. Two CSS tests initially passed or failed for the wrong reason because Vitest returned empty stylesheet text; fixed the config and added a non-empty guard test; confirmed with the mutation check above.
3. Frontend typecheck failed on a Node import; replaced with Vite `?raw` imports instead of adding a dependency.

**NOT verified (honest limits):**
- `docker compose config/build/up`, the Dockerfiles and nginx config: **no Docker in the build sandbox. BLOCKED, needs you to run.** The `postgres:18` data-volume mount path (`/var/lib/postgresql`) is my assumption and must be confirmed on first run.
- nginx/SPA security headers and the rendered page in a browser: no browser available. **BLOCKED**; screenshots needed.
- Backend tests ran on **SQLite** (the fallback in `config/settings/test.py`); nothing PostgreSQL-specific is tested yet. CI is configured to run them on PostgreSQL 18 once pushed to GitHub (not yet run).
- CI workflow: written, never executed; action versions need checking.
- The Docker base image tags are not pinned to digests.
- Migrations run at container start in M0; the separate migration vs runtime DB roles (design requirement) arrive with M1.

## 2026-12-03: M1 Authentication, roles, audit log
**Scope delivered:** custom user model with three roles (database-level CHECK); Argon2id hashing, 12-character minimum plus common-password and similarity validators; session sign-in/out/me endpoints with CSRF (including login CSRF), rotating session key, 30 min idle and 12 h absolute lifetimes; hash-keyed lockout (5 failures, 15 min) with identical behaviour for known/unknown users; per-IP rate limit; role permission layer with a role-by-endpoint test matrix and a guard that fails if any API route is missing from it; append-only audit module (ORM, PostgreSQL trigger, restricted role), Admin-only audit list API; `create_first_admin` command; `apply_db_grants` least-privilege role command; consistent error format; trusted-proxy-aware client IP; React sign-in page, auth state, route protection, sign-out, session-expiry message, CSRF-aware API client. Added dev dependency `@testing-library/user-event` 14.6.14.

**Evidence (commands executed in the build sandbox; PostgreSQL 16.15 installed from Ubuntu packages, Python 3.12.3, Node 22):**
| Check | Result |
|---|---|
| Backend `ruff check` / `ruff format --check` | All checks passed! / 50 files already formatted |
| `manage.py check`; `makemigrations --check` | System check identified no issues (0 silenced).; No changes detected |
| Backend tests on **PostgreSQL 16.15** (real DB, incl. DB-only tests) | 83 passed in 18.24s |
| Backend tests on SQLite (PostgreSQL-only tests skipped) | 73 passed, 10 skipped in 17.90s |
| `pip-audit -r requirements.txt` | No known vulnerabilities found |
| Frontend eslint / tsc / prettier | pass / pass / All matched files use Prettier code style! |
| Frontend tests (Vitest, jsdom) | Tests 30 passed (30) |
| `npm run build` | ✓ built in 234ms |
| `npm audit` | found 0 vulnerabilities |

**End-to-end run on real PostgreSQL:** migrated as owner, created the runtime role, created an admin via the command, then ran the application *as the restricted role*: wrong password 401, correct password 200, Admin audit list 200, logout 204 then `me` 401; attempts to UPDATE/DELETE audit rows, drop a table, or write migration history were all refused by the database. Stored hash prefix `argon2$argon2id$`.

**Mutation checks (protection deliberately removed; the tests must fail):** analyst allowed on an admin endpoint, login CSRF check removed, lockout disabled, absolute session timeout removed, audit control-character stripping removed, audit trigger not created, audit REVOKE removed, CSRF header not sent, route protection removed, cache not cleared on sign-out: **all detected**. Two gaps were found by this exercise and fixed (an invalid test mutation of mine, and no test for clearing cached data on sign-out).

**Defects found and fixed during M1:**
1. `apply_db_grants` tried to restate `NOSUPERUSER` when rotating the runtime role's password, which PostgreSQL refuses for a non-superuser owner. Now only the password is altered, and the role's attributes are checked afterwards (fails closed if privileged). A test covers both.
2. A raw-SQL test insert omitted a NOT NULL column (test bug, fixed).
3. Test cleanup used `DROP OWNED BY`, unavailable to a plain CREATEROLE user on PostgreSQL 16+ (replaced by explicit REVOKE + DROP ROLE).
4. A weak-password test expectation was wrong: Django's similarity validator only rejects near-identical values (see limitations).
5. Double navigation after sign-in made a UI test flaky; the signed-in state is now the single trigger. Error focus now runs after the message renders.

**NOT verified (honest limits):**
- **Docker:** the new Compose start-up sequence (migrate, apply grants, serve as runtime role) and nginx behaviour are unrun. BLOCKED, needs you.
- **Browser/visual:** the sign-in page has only jsdom tests; layout, contrast in a real browser, dark mode and keyboard flow need your screenshots. BLOCKED.
- **PostgreSQL 18:** everything ran on 16.15. CI and your Docker run must confirm 18.
- `Secure` cookie flag and HSTS are checked in settings tests only, not over real HTTPS.

**Known limitations / design trade-offs:**
- DRF rate-limit counters are per process (local memory), so with 2 gunicorn workers the IP limit is effectively doubled. The lockout (database-backed) is exact. A shared cache is a later option.
- Lockout can be used to lock a known user out for 15 minutes (inherent trade-off); there is no admin unlock yet.
- The similarity validator misses passwords like a username repeated three times; we rely on the 12-character minimum and the common-password list.
- Password change and user-management endpoints do not exist yet (M10), so password-change session invalidation is untested; role changes and user changes are not yet audited because they do not exist.
- The audit trail covers sign-in success/failure/block/lock, sign-out and first-admin creation so far; further actions are added with their features.
- No audit UI yet (M6).

## 2026-12-04: First real run in Docker (user-reported, from a screenshot)
- On the user's Windows PC the Compose stack was built and started (`docker compose up --build`), the first Admin was created with `create_first_admin`, and sign-in succeeded in a browser: the page shows "Signed in as <username> (Admin)", the foundation page, IBM Plex fonts and the light theme.
- **This is evidence that** the Dockerfiles, the Compose start-up sequence (migrate, apply grants, serve as the runtime database role), the nginx proxy, session cookies and CSRF over `http://localhost`, and the React build all work together. It was a user-run check, not one I executed.
- Issues the user hit: (1) the placeholder syntax `<value>` in my instructions is invalid in PowerShell (documentation fix: use plain values); (2) port 8080 was already in use on the PC, so a different host port was needed. README to mention both.
- **Still not verified:** the sign-in page itself, wrong-password and lockout behaviour in a browser, mobile/tablet widths, dark mode, keyboard navigation, nginx response headers, the PostgreSQL version actually running in the container, and that the web process runs as the restricted role (checks provided to the user).

## 2026-12-04: M1.1 fixes found by the user's first Docker run
**Found by the user's `curl.exe` output and psql attempt:**
1. **nginx header inheritance bug (mine):** nginx does not inherit `add_header` from the server block into a location that defines its own, so single-page-app responses lacked `Permissions-Policy`; and API responses carried duplicate security headers (nginx's SPA policy plus Django's stricter one). Fixed: headers moved to `frontend/security-headers.conf`, included in the static locations only; the `/api/` location adds none.
2. **`HEAD` on the liveness endpoint returned 405** (monitors and load balancers often use HEAD). Fixed, with a test.
3. **My psql commands assumed the default role name `sla`**; the user's `.env` uses different names, so they failed. README now shows commands that read the names from the container's own environment.
4. **Port 8080 already in use required hand-editing the compose file.** The published port is now `SLA_WEB_PORT` in `.env` (default 8080).

**Verification of the fixes (executed in the sandbox):** nginx 1.24 installed; `nginx -t` passes with the real config. With real nginx in front of Django on real PostgreSQL 16.15: the SPA page, a static asset and the `/login` fallback return each security header exactly once, including `Permissions-Policy`, `Cross-Origin-Opener-Policy` and `Cross-Origin-Resource-Policy`; assets carry `Cache-Control: public, max-age=31536000, immutable`; API responses carry each header exactly once with Django's `default-src 'none'` policy; `HEAD` returns 200; sign-in through the proxy (CSRF cookie + header) returns 200 and `/auth/me` 200; logout without the CSRF header returns 403. Backend tests after the fixes: **84 passed on PostgreSQL 16.15; 74 passed, 10 skipped on SQLite**; ruff clean.
**Still not verified by me:** the Docker images themselves and `nginxinc/nginx-unprivileged` (the sandbox used Ubuntu's nginx with the same configuration), the client IP seen behind Docker Desktop's network, and the browser rendering of the sign-in page, mobile and dark mode.

**Addendum (4 Dec 2026, later):** the user's re-run showed the M1.1 patch had **not** been applied to the project folder (the Docker build log showed the old Dockerfile, a cached app image, and the web container not recreated; headers and HEAD behaved exactly as before). Also, `psql -c "\du"` lost its backslash somewhere between Windows PowerShell and the container (error `syntax error at or near "du"`); README now uses a plain SQL query on `pg_roles` instead. Fix status therefore remains **unverified on the user's machine** until the patch is applied and re-checked.

**Addendum (4 Dec 2026, user re-run after applying the patch):** the Docker build now shows the 4-step web image (including `COPY security-headers.conf`) and a rebuilt app image. **Verified on the user's machine:** the SPA response at `/` now carries each security header once, including `Permissions-Policy`, `Cross-Origin-Opener-Policy` and `Cross-Origin-Resource-Policy`; `Cache-Control: no-cache` on the page. **Not yet verified on the user's machine:** API headers (single copies), HEAD on the liveness endpoint (the API returned `502 Bad Gateway` because the request was sent in the same second the app container started, while it was still running migrations and grants; a retry is needed), and the database role checks (command output was truncated when pasted). Proposed improvement for the next patch: a health check on the app container and `web` waiting for it, so nginx does not answer 502 during start-up.

## 2026-12-04: M2 Parsing core (Linux authentication logs)
**Scope delivered:** `logs` app (source, upload, event, parse-failure tables and migrations); bounded LF-only line reader (8 KiB cap); sanitiser that makes control, bidi and invisible characters visible; auth-log parser for traditional and ISO 8601 syslog envelopes with 15 event types (sshd incl. `sshd-session`, PAM sessions and failures, sudo, connection events, repeat notices); timezone, year-rollover and DST handling; anti-forgery tail parsing; de-duplication key with in-file occurrence index; ingestion service (one transaction per file, failure cap, exact counters); synthetic fixture library (11 files, documentation IP ranges only); `sample-logs/` for demonstrations; container health check; `PARSING_SPECIFICATION.md`. No new dependencies. The upload endpoint, worker and UI are M3: nothing in M2 is reachable from the web interface yet.

**Evidence (executed in the build sandbox):**
| Check | Result |
|---|---|
| Backend `ruff check` / `ruff format --check` | All checks passed! / 66 files already formatted |
| `manage.py check`; `makemigrations --check` | System check identified no issues (0 silenced).; No changes detected |
| Backend tests, **PostgreSQL 16.15** (real database) | 193 passed, 1 skipped in 18.18s |
| Backend tests, SQLite (PostgreSQL-only tests skipped) | 182 passed, 12 skipped in 15.16s |
| `pip-audit -r requirements.txt` (no new dependencies in M2) | No known vulnerabilities found |
| Frontend tests (unchanged in M2) | Tests 30 passed (30) |

**Parser-specific tests:** 42 parser behaviour tests; 41 hostile-input tests (forged usernames, control characters, 17 adversarial timing lines each parsed in under 0.25 s, a 3000-line seeded random fuzz run that never raised); 26 database tests (fixture counts, malformed input, hostile bytes, de-duplication, atomic rollback, constraints, `inet` type). Acceptance criteria exercised at service level: AC-ING-03, AC-ING-04, AC-ING-06 (as stored text), AC-ING-07 (burst of 8 identical lines kept; re-upload adds none), AC-ING-08 (forged address not trusted). The upload-endpoint parts of AC-ING-01/02/05 are M3.

**Mutation checks (deliberately broken, tests must fail): all 11 CAUGHT:** forgeable earliest-candidate endpoint search, dedup ignoring the occurrence index, NUL not neutralised, CR not stripped, over-long lines not bounded, year rollover disabled, DST not flagged, failure cap removed, ingestion not atomic, existing duplicates not skipped, unknown lines misclassified.

**Measured baseline (NFR-PERF-01, informational):** 7.8 MB / 80,000 synthetic lines ingested in 10.4 s (about 7,700 lines/s) on a 1-CPU sandbox with PostgreSQL 16.15. This is a measurement of the parse-and-store service only, not of the whole upload flow, and not a statement about your machine.

**End-to-end check as the restricted database role:** after `migrate` and `apply_db_grants`, the web role ingested the brute-force fixture (19 events from a single address, 0 failures) and was refused `DROP TABLE`, `ALTER TABLE` and `UPDATE audit_records`.
**Health check:** tested against gunicorn with production settings (host validation and HTTPS redirect on): passes when healthy, fails when no server runs; a plain request is redirected (301) and a wrong Host is refused (400), so the script sends the permitted host and the proxy header.

**Defects found and fixed during M2:** a model field named `timezone` shadowed the imported module (caught by startup); one test contained a vacuous assertion (`... or True`), removed; the CRLF test was too weak to detect a stray carriage return and was strengthened (mutation then caught).

**NOT verified:** the Docker health check and `service_healthy` ordering on your machine (BLOCKED: needs you); PostgreSQL 18 (sandbox runs 16.15); behaviour on real-world logs: only synthetic fixtures were used, so real systems may produce formats or messages not covered (they would appear as `log.unclassified` events or parse failures, which is the intended visible behaviour); any other log type (web-server, Windows, firewall) has no parser.

**Known limitations:** see `PARSING_SPECIFICATION.md` section 9 (repeat notices understate counts, hostnames instead of addresses hide the source from IP rules, wrong assumed year/timezone gives wrong times silently, overlapping rotated files may keep one extra copy).

## 2026-12-04: M2.1 (user-run backend tests on Windows, and two fixes)
- **Verified on the user's machine:** a fresh Python 3.12 virtual environment on Windows, `pip install -r requirements-dev.txt`, then `pytest -q`: **182 passed, 12 skipped in 5.2 s**. This matches the sandbox's SQLite run exactly (182 passed, 12 skipped), so the M2 parser, ingestion and security tests behave identically on Windows. The 12 skipped tests need PostgreSQL.
- **Observed, not yet fixed:** the running containers were stopped and the app log still listed only the pre-M2 migrations (no `logs`), so the M2 patch has been applied to the source files but the Docker images have **not been rebuilt yet**. The user's attempt to run the PostgreSQL tests failed because port 5432 was already in use on their PC (another PostgreSQL), and the command used placeholder credentials.
- **Fix 1 (dependency, justified under SR-DEP-03):** `tzdata==2026.6` is now a pinned runtime dependency. The parser converts log times with the standard `zoneinfo` module, which needs an IANA time-zone database; Windows and minimal container images may not provide one, and a missing database would make every non-UTC upload fail. `pip-audit`: no known vulnerabilities.
- **Fix 2:** `docker-compose.dev.yml` publishes the database on `SLA_DB_DEV_PORT` (default 5432) so it can avoid a port already taken on the host.
- Re-verified after the change in the sandbox: SQLite 182 passed / 12 skipped; PostgreSQL 16.15 193 passed / 1 skipped.
- **Still BLOCKED (needs the user):** rebuild and start the stack (`docker compose up -d --build`), confirm the app is healthy and `logs.0001_initial` is applied, and the PostgreSQL-only tests against PostgreSQL 18.

## 2026-12-04: M2 verified in Docker on the user's machine; two findings
**Verified by the user's run (Windows, Docker Desktop):** the rebuilt stack started in the intended order: `sla-db-1` Healthy (postgres:18 image), `sla-app-1` **Healthy** after about 12 s, `sla-web-1` started afterwards. `docker compose ps` shows the app "healthy" and the web container only on `127.0.0.1:8081`; `manage.py showmigrations logs` shows `[X] 0001_initial`, so the M2 migration applied on PostgreSQL 18. This verifies the container health check and the `service_healthy` ordering (T-027) and the start-up sequence (migrate, refresh grants, serve as the restricted role) with the new tables.
**Finding 1 (build hygiene, fixed):** the app build transferred a 122 MB context because the user's local `backend/.venv` (created to run tests on Windows) was sent to Docker and copied into the image. `backend/.dockerignore` now excludes `.venv`, `venv`, `env`, `.git`, caches, `.env` and `tests`. The image works but is bloated until rebuilt.
**Finding 2 (instructions, fixed):** the second database-check attempt failed because (a) the virtual environment was not active (`No module named 'django'`), (b) placeholder text such as "the user from .env" was typed literally, and (c) Windows PowerShell removes double quotes nested inside a single-quoted argument, so `psql -c "show server_version"` arrived as `show`. README now (a) activates the environment, (b) loads values from `.env` automatically, (c) pipes SQL through standard input with no nested quotes. Earlier database-check outputs that showed no rows were probably affected by the same quoting problem, so they are **not** counted as verification.
**Still open:** PostgreSQL-only tests against the Docker PostgreSQL 18 (needs the corrected commands); the exact PostgreSQL 18 minor version; sign-in page screenshots at normal width, about 375 px and dark mode.

## 2026-12-06: M3 Upload and ingestion
**Scope delivered:** upload endpoint with layered validation; private quarantine storage; PostgreSQL-backed job queue and a separate worker process (`manage.py run_worker`) with retries, stale-job recovery and no re-processing of completed uploads; upload list/detail/failure APIs; React screens (upload form, status page that polls until the worker finishes, upload history, failed-lines table) and role-aware navigation; worker service and private uploads volume in Docker Compose; `healthcheck`-gated start order. No new dependencies. Not in M3: deleting uploads, running detection after ingestion (M5), searching events (M4).

**Evidence (executed in the build sandbox):**
| Check | Result |
|---|---|
| Backend `ruff check` / `ruff format --check` | All checks passed! / 78 files already formatted |
| `manage.py check`; `makemigrations --check` | System check identified no issues (0 silenced).; No changes detected |
| Backend tests, **PostgreSQL 16.15** | 328 passed, 1 skipped in 38.09s |
| Backend tests, SQLite (PostgreSQL-only tests skipped) | 317 passed, 12 skipped in 36.07s |
| `pip-audit -r requirements.txt` (no new dependencies in M3) | No known vulnerabilities found |
| Frontend tests (Vitest, jsdom) | Tests 57 passed (57) |
| Frontend | lint pass, types pass, build pass, npm audit: found 0 vulnerabilities |

**Backend tests added in M3 (about 135):** storage and validation units; upload endpoint (accepted, rejected, role access, rate limit, duplicates, hostile names, markup as inert text, audit contains no file content); worker (claim order, success, retries, permanent errors, tampered stored names, stale jobs, already-done skip, replay safety, management command). Acceptance criteria exercised: AC-ING-01 to AC-ING-06 end to end, plus the role and audit checks.
**Frontend tests added (27):** form validation, multipart request with CSRF header, server error mapping (409 with link, 413, 415, field errors, network), polling that stops at a final state, warnings, failed upload, hostile file names rendered as text, history pagination and empty states, failures table, role-based navigation.

**End-to-end run (sandbox; real nginx 1.24 in front of Django and a separate worker process, both connected to PostgreSQL 16.15 as the restricted `sla_runtime` role):** analyst upload of `bruteforce.log` returned 202, the worker finished it (19 lines read, 19 stored, 0 failed, no warnings); the same file again returned 409 with the first upload's id; `malformed.log` produced 8 listed failures (readable by a Viewer); content that is not text, a `.exe` name, an empty file and a 10.9 MB file were refused with 415, 415, 400 and 413 and nothing was stored; a `../../etc/cron.d/x.log` name was stored as a random 32-hex file with mode 600 and shown as `x.log`; a Viewer upload got 403 and anonymous access 401; the Admin audit trail showed `source.created`, `upload.created` and `upload.completed`; every database connection in use was the restricted role. A 13 MB upload is stopped by nginx with an HTML 413 page, which led to a client fix (see below).

**Mutation checks (protection deliberately removed; tests must fail):** backend 17 of 18 removals caught at first run: content sniffing, extension check, Content-Length requirement, file-name base-name reduction, stored-name format check, duplicate detection, Viewer upload permission, orphaned-file cleanup, upload rate limit, world-readable storage, the worker's error-message leak, retrying permanent errors, re-processing completed uploads, stale-job recovery, FIFO order, retry limit, and the storage-level size limit. The one that was not caught is the **view-level size check**: that is by design, because the storage layer enforces the same limit independently (removing either layer alone does not open a gap; each has its own test). Frontend 6 of 6 caught: multipart sent as JSON, client extension check, polling, Viewer shown the upload link, Viewer shown the form, route protection.

**Defects and design problems found and fixed during M3:**
1. The worker's connection housekeeping closed the connection held by a test's wrapping transaction; it now applies only to the long-running loop.
2. **Design flaw:** if a worker died after committing but before closing the job, the retry would have overwritten the real counters with "0 stored, N duplicates". Completed uploads are now never re-ingested (tested, mutation-checked).
3. A vacuous assertion in one of my own tests was removed.
4. nginx's own 413/502 pages are HTML, so the browser would have shown only "The request failed". The client now shows "The file is too large to upload" and "The server is not available right now" (tested).
5. A UTF-8 byte-order mark would have made the first log line unparseable; it is now ignored.
6. A mutation test run hung because a deliberately broken retry counter retried forever (a test-harness limit, not a product bug); `worker.py` was restored and verified line by line afterwards.

**NOT verified (honest limits):**
- **Docker:** the new worker service, uploads volume, `service_healthy` ordering of the worker, and the Dockerfile's `/data/uploads` permissions have not been run (BLOCKED: needs you). The end-to-end run used sandbox processes, not containers.
- **Browser:** the upload screens have unit tests only; layout, keyboard use, dark mode and the real file-picker are unchecked (BLOCKED: needs your screenshots and a manual upload).
- **PostgreSQL 18** (sandbox runs 16.15); real log files from real systems; very large files near the limit through the full stack (the 10.9 MB refusal was tested, a 9 to 10 MiB acceptance through nginx was not).
- Concurrency of several workers claiming jobs at once (the SQL is `SKIP LOCKED`, but only one worker was run).
- **Limitations:** original files are kept after parsing and there is no delete yet, so disk use grows; progress is by polling a status, not a per-line progress bar; any Analyst or Admin can upload into any existing log source (there are no per-source permissions yet).

## 2026-12-06: M4 Event search and filtering
**Scope delivered:** event search API (time range, severity, source address or CIDR network, username, host, event type, log source, upload, keyword, sorting, paging) with strict validation; event detail and form-facets endpoints; PostgreSQL trigram index for keyword search; per-statement timeout with a clear error; 10,000-result paging window; React Events page (filter form, removable filter chips, sortable columns with `aria-sort`, result count, paging that keeps filters, all UI states) and Event detail page (raw line first, parsed fields, extra details, copy button, related-event links, back link that restores the exact search); severity badge using a shape plus a word; "View the events from this upload" link. No new dependencies. Not in M4: CSV export, saved searches, charts, detection.

**Evidence (executed in the build sandbox):**
| Check | Result |
|---|---|
| Backend `ruff check` / `ruff format --check` | All checks passed! / 83 files already formatted |
| `manage.py check`; `makemigrations --check` | System check identified no issues (0 silenced).; No changes detected |
| Backend tests, **PostgreSQL 16.15** | 429 passed, 2 skipped in 55.86s |
| Backend tests, SQLite (PostgreSQL-only tests skipped) | 412 passed, 19 skipped in 49.65s |
| `pip-audit -r requirements.txt` (no new dependencies in M4) | No known vulnerabilities found |
| Frontend tests (Vitest, jsdom) | Tests 90 passed (90) |
| Frontend | lint pass, types pass, build pass, npm audit: found 0 vulnerabilities |

**New tests:** about 100 backend tests (the central one compares the API with an independent Python implementation over **80 random filter combinations on 300 generated, tie-heavy events**, comparing complete result sets across all pages; also boundaries, time-zone offsets, IPv4/IPv6/CIDR, 12 sort orders paged in sevens with checks for no skipped or repeated rows, keyword and wildcard handling, 9 hostile strings in 3 text filters plus 8 structured-filter probes, validation messages, unknown parameters, the result window, query counts, detail and facets, role access, timeout handling) and 33 frontend tests.
**Acceptance criteria exercised:** AC-SRCH-01 (combined filters return exactly the matching events), AC-SRCH-02 (sorting and pagination consistent), AC-AUTH-04 (injection probes in search fields cause no injection).

**End-to-end run (real nginx in front of Django and a worker, PostgreSQL 16.15, restricted role):** four sample logs were uploaded and processed (41 events), then searched over HTTP: all 41; CIDR `203.0.113.0/24` 32; exact `203.0.113.50` 19; root + low + keyword "Failed PASSWORD" 12; the 10-second window 02:14:10 to 02:14:20 gave 6 including both end points; a stored injection-looking username matched exactly 1 and a similar probe 0; a Viewer could run the same search; the same four counts taken directly from the database matched (41, 32, 19, 12). Error cases returned `unknown_parameter`, `result_window_too_large` and a 3-character-minimum message.

**Performance measurement (NFR-PERF-02), 1,000,000 synthetic events, PostgreSQL 16.15, one CPU, warm cache, medians of three runs, with the real 30 s timeout active:**
```
case                                        rows  count ms   page ms  plan of the page query
no filters, newest first                 1000000        52         3  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
last day                                   49601         4         3  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
source_ip exact, very common               52627         5         3  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
source_ip exact, rare                         70         1         3  Index Scan (backward) ev_srcip_time_idx logs_event; sort: quicksort
source_ip CIDR /24                        334672        43         3  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
source_ip CIDR /16 (almost everything)    899734        92         4  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
username + last day                         2670         2         3  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
severity=low (about 40%)                  399527        49         3  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
severity=critical (no rows)                    0         1         1  Index Scan (backward) ev_sev_time_idx logs_event; sort: quicksort
event_type + hostname                      59809       187         3  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
keyword 'Failed password' (common)        299283       467         3  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
keyword '10.0.0.0' (about 5%)              26084       463         4  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
keyword 'user299' (rare)                    1151        10        10  Bitmap Index Scan ev_msg_trgm_idx; sort: top-N heapsort
keyword 'zzq' (no match)                       0         1         1  Bitmap Index Scan ev_msg_trgm_idx; sort: quicksort
keyword + last day                         14871        26         3  Index Scan (backward) ev_time_idx logs_event; sort: quicksort
sort by severity, no filter              1000000        40       572  Seq Scan logs_event; sort: top-N heapsort
sort by -source_ip, no filter            1000000        38       139  Index Scan (backward) ev_srcip_time_idx logs_event; sort: quicksort
sort by username, no filter              1000000        40        95  Index Scan ev_user_time_idx logs_event; sort: quicksort
sort by -severity + last day               49601         4        41  Index Scan ev_time_idx logs_event; sort: top-N heapsort
upload filter (all rows)                 1000000        40         3  Index Scan (backward) ev_time_idx logs_event; sort: quicksort

deep page (rows 999,951 to 1,000,000, newest first): 649 ms
last page inside the 10,000-result window (rows 9,951 to 10,000): 10 ms
```
Reading: every page of results came back in about 1 to 10 ms except sorts that cannot use an index (severity 572 ms, source address 139 ms, username 95 ms). The slowest part is the **result count** for broad keyword searches (about 0.47 s). Everything is far inside the proposed target of 2 s. Selective filters use their own index; common ones walk the time index backwards and stop after 50 hits; rare keywords use the trigram index. **Caveats:** the data is synthetic and uniform in shape; a cold cache is slower (the first deep-page read took 5.2 s before warming up, which is why paging is capped); a bigger table or a slower disk will give different numbers; PostgreSQL 18 was not measured.

**Mutation checks (protection deliberately removed; tests must fail): all 12 CAUGHT:** `to` and `from` made exclusive, severity filter ignored, no primary-key tie-break, unknown parameters accepted, keyword treated as a regular expression, severity sorted alphabetically, result-window cap removed, heavy columns loaded for the list, log source not joined (N+1), statement timeout not translated, event list without permission check, CIDR search reduced to the network address (PostgreSQL). Frontend mutation checks from M3 still pass.

**Defects and weaknesses found and fixed during M4:**
1. The route-coverage guard in the role matrix failed because I forgot to register the new detail route: the guard did its job.
2. My IP-sort test compared addresses as text; PostgreSQL sorts the `inet` type numerically (IPv4 before IPv6). The code was right and the test was wrong.
3. The "no query per row" test used an arbitrary threshold and would not have noticed a missing join; it now asserts exactly two queries touch the application's tables, and a mutation confirmed it.
4. An effect-based form reset broke a lint rule; replaced with the recommended render-time pattern.
5. Deep paging: jumping to the last page of a million events took 5.2 s cold; searches are now limited to the first 10,000 results with a clear message.
6. One benchmark script bug (wrong import path, duplicate timing call) and a plan printer that hid index names, fixed so the plans are readable.

**NOT verified (honest limits):**
- **Docker:** the migration step now runs with no statement timeout; the container start-up sequence with the new migration (including creating the `pg_trgm` extension as the database owner) has not been run (BLOCKED: needs you). In the sandbox the owner role is not a superuser; in Docker it is.
- **Browser:** the Events and detail pages have unit tests only; layout, keyboard use, dark mode, the date inputs and the copy button in a real browser are unchecked (BLOCKED: needs your screenshots).
- **PostgreSQL 18**, real-world log volumes and shapes, and performance on your machine.
- Accessibility has not been audited with an automated tool or a screen reader.

**Known limitations:** substring search cannot rank or stem; CIDR search needs PostgreSQL; the count for a very broad keyword search is the slowest step (about 0.5 s at a million events); results beyond the first 10,000 cannot be paged to (narrow the filters); times are shown only in UTC; no export yet (P1); no saved searches; the event detail is a page, not the side panel shown in the wireframes (D-045).
