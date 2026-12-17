# TASK TRACKER

**Status key:** NOT STARTED · IN PROGRESS · BLOCKED · COMPLETED · VERIFIED · NOT APPLICABLE
**Rule:** COMPLETED = implemented; VERIFIED = tests/evidence executed and recorded. Updated at the end of milestone M4 (6 Dec 2026). Tasks outside M0 to M4 are NOT STARTED.
**VERIFIED** below means automated tests were executed (see CHANGELOG evidence); anything needing a browser or Docker is called out separately as BLOCKED.

| ID | Milestone | Task | Pri | Depends | Status |
|---|---|---|---|---|---|
| T-001 | M0 | Repo structure, README skeleton, .gitignore, .env.example (no secrets) | P0 | none | COMPLETED |
| T-002 | M0 | Django project + settings split (dev/prod), env config | P0 | T-001 | VERIFIED |
| T-003 | M0 | React + TS + Vite shell, routing, token CSS | P0 | T-001 | VERIFIED |
| T-004 | M0 | Lint, format, type-check, test runners (pytest, Vitest) | P0 | T-002, T-003 | VERIFIED |
| T-005 | M0 | Docker Compose files (db, app, worker, web) | P0 | T-002 | VERIFIED in practice by your screenshot (4 Dec 2026): stack builds, starts, serves and signs in. Header/volume details not individually checked |
| T-006 | M0 | CI workflow (tests, lint, dependency audit) | P1 | T-004 | COMPLETED (not run; runs on GitHub) |
| T-007 | M0 | Security headers/CSP baseline | P0 | T-002 | COMPLETED (API headers VERIFIED; nginx/SPA headers BLOCKED: needs Docker + browser) |
| T-010 | M1 | User model, roles, Argon2id | P0 | T-002 | VERIFIED |
| T-011 | M1 | Login/logout/me, session + CSRF | P0 | T-010 | VERIFIED |
| T-012 | M1 | Throttling and lockout | P0 | T-011 | VERIFIED |
| T-013 | M1 | Permission layer + role×endpoint tests | P0 | T-010 | VERIFIED |
| T-014 | M1 | Append-only audit module | P0 | T-010 | VERIFIED |
| T-015 | M1 | First-admin setup command | P0 | T-010 | VERIFIED |
| T-016 | M1 | Sign-in UI + auth state | P0 | T-011, T-003 | VERIFIED (unit tests). Signed-in page seen in a real browser (your screenshot); sign-in page, mobile and dark mode still BLOCKED: need screenshots |
| T-017 | M1 | Audit list API (Admin only: filters, pagination) | P0 | T-014 | VERIFIED |
| T-018 | M1 | Least-privilege DB runtime role + grants command + audit append-only trigger | P0 | T-014 | VERIFIED on PostgreSQL 16.15; Docker start-up sequence BLOCKED (needs Docker) |
| T-020 | M2 | Event schema + migration | P0 | T-002 | VERIFIED (automated tests, PostgreSQL 16.15) |
| T-021 | M2 | Fixture library (clean, burst, spray, success-after-fail, malformed, forged, long line, injection) | P0 | none | VERIFIED (automated tests, PostgreSQL 16.15) |
| T-022 | M2 | auth.log parser + normalization | P0 | T-020, T-021 | VERIFIED (automated tests, PostgreSQL 16.15) |
| T-023 | M2 | Timezone/year/rollover handling | P0 | T-022 | VERIFIED (automated tests, PostgreSQL 16.15) |
| T-024 | M2 | Dedup hash with occurrence index | P0 | T-022 | VERIFIED (automated tests, PostgreSQL 16.15) |
| T-025 | M2 | Parse-failure recording + control-char neutralization | P0 | T-022 | VERIFIED (automated tests, PostgreSQL 16.15) |
| T-026 | M2 | Parser robustness/timing tests | P0 | T-022 | VERIFIED (automated tests, PostgreSQL 16.15) |
| T-027 | M2 | Container health check; web waits for a healthy app (stops 502 at start-up) | P0 | T-005 | VERIFIED locally (gunicorn, production settings); Docker run BLOCKED: needs you |
| T-030 | M3 | Upload endpoint + validation | P0 | T-013, T-025 | VERIFIED (automated tests + end-to-end run through nginx on PostgreSQL 16.15) |
| T-031 | M3 | Quarantine storage (random names) | P0 | T-030 | VERIFIED (automated tests + end-to-end run through nginx on PostgreSQL 16.15) |
| T-032 | M3 | Job queue + worker | P0 | T-030 | VERIFIED (automated tests + end-to-end run through nginx on PostgreSQL 16.15) |
| T-033 | M3 | Batch idempotent insert | P0 | T-024, T-032 | VERIFIED (automated tests + end-to-end run through nginx on PostgreSQL 16.15) |
| T-034 | M3 | Upload status/summary API + failures view | P0 | T-032 | VERIFIED (automated tests + end-to-end run through nginx on PostgreSQL 16.15) |
| T-035 | M3 | Upload UI (form, progress, summary) | P0 | T-034, T-003 | VERIFIED (unit tests); rendering in a real browser BLOCKED: needs your screenshots |
| T-040 | M4 | Events query service + filters + pagination | P0 | T-033 | VERIFIED (automated tests, end-to-end run through nginx, 1,000,000-event benchmark on PostgreSQL 16.15) |
| T-041 | M4 | Keyword search (Postgres FTS/trgm) | P0 | T-040 | VERIFIED (automated tests, end-to-end run through nginx, 1,000,000-event benchmark on PostgreSQL 16.15) |
| T-042 | M4 | Event detail API | P0 | T-040 | VERIFIED (automated tests, end-to-end run through nginx, 1,000,000-event benchmark on PostgreSQL 16.15) |
| T-043 | M4 | Events UI (table, filter bar, detail panel) | P0 | T-040, T-003 | VERIFIED (unit tests); rendering in a real browser BLOCKED: needs your screenshots |
| T-050 | M5 | Rule engine + rule config/versioning | P0 | T-033 | NOT STARTED |
| T-051 | M5 | R1 failed-login threshold | P0 | T-050 | NOT STARTED |
| T-052 | M5 | R2 multi-user failures from one IP | P0 | T-050 | NOT STARTED |
| T-053 | M5 | R3 success after repeated failures | P0 | T-050 | NOT STARTED |
| T-054 | M5 | Alert upsert + fingerprint + evidence links + cap | P0 | T-050 | NOT STARTED |
| T-055 | M5 | Alert lifecycle, history, concurrency | P0 | T-054, T-014 | NOT STARTED |
| T-056 | M5 | Rule docs (logic, FP, FN) | P0 | T-051 | NOT STARTED |
| T-057 | M5 | Alerts UI (list, split detail, evidence strip) | P0 | T-055, T-003 | NOT STARTED |
| T-060 | M6 | Dashboard aggregates API (+ provenance filters) | P0 | T-054 | NOT STARTED |
| T-061 | M6 | Dashboard UI + empty states | P0 | T-060 | NOT STARTED |
| T-062 | M6 | Rules pages (read) | P0 | T-056 | NOT STARTED |
| T-063 | M6 | Audit log page | P0 | T-014 | NOT STARTED |
| T-064 | M6 | Responsive and state pass; screenshots from user | P0 | T-057, T-061 | NOT STARTED |
| T-070 | M7 | End-to-end scenario test (upload → alert → triage) | P0 | M1..M6 | NOT STARTED |
| T-071 | M7 | Dependency audit and security checklist run | P0 | M1..M6 | NOT STARTED |
| T-072 | M7 | Docs refresh + known limitations | P0 | M1..M6 | NOT STARTED |
| T-080 | M8 | Timeline/correlation/notes/incidents | P1 | M7 | NOT STARTED |
| T-090 | M9 | CSV export, masking, retention/deletion | P1 | M7 | NOT STARTED |
| T-100 | M10 | Web-server parser, rule edit UI, user admin | P1 | M7 | NOT STARTED |
