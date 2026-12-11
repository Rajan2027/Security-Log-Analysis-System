# DEVELOPMENT ROADMAP

**Phase:** 08 | **Status:** DRAFT [PROPOSED], awaiting your approval. No code exists yet.

## 1. Delivery principles
1. **Vertical, verifiable slices:** each milestone ends with something that runs and is tested.
2. **Parser first:** detection is only as good as parsing, so parsing and fixtures come before UI.
3. **Tests before trust:** nothing is marked VERIFIED without executed evidence (command + result recorded in CHANGELOG.md).
4. **Approval per milestone:** before code changes in each milestone I will inspect the current project, state the planned changes and regression risks, and wait for your approval (master prompt, section 15).
5. **Cut order if time is short:** P1 features → dark theme → global search → rule threshold editing. The P0 MVP is protected.

## 2. What I can and cannot verify (environment check, 2 Dec 2026)
I inspected the sandbox I would build in.
| Capability | Status in my environment | Consequence |
|---|---|---|
| Python | 3.12.3 present | Backend development and pytest: **can run** |
| Node / npm | Node 22 present, npm works | Frontend build, lint, unit tests: **can run** |
| Docker / Docker Compose | **Not available** | Compose setup is **written but not run by me**; you must run it and report results |
| PostgreSQL | **Not installed**; package not found without an apt index refresh (unconfirmed) | Postgres-specific behaviour (inet, `ON CONFLICT`, full-text, DB role permissions) must be verified on a real Postgres: I will try apt update / a bundled-Postgres PyPI package in M0; otherwise **you verify with Docker** |
| Browser for screenshots | **None installed**; browser download hosts are not in my network allow-list | I **cannot** produce or inspect screenshots here. Visual/responsive QA = you run the app and send screenshots; I review them |
| Resources | 1 CPU, ~4 GB RAM | Fine for unit tests and small fixtures; not for load testing |
| Package registries | PyPI and npm reachable | Dependencies installable; Django 5.2.x and 6.x both available |

This means the master prompt's "run the application and inspect screenshots" requirement needs your participation. I will mark each such item **BLOCKED (needs user environment)** rather than claim it.

## 3. Milestones
Effort = my estimate of focused working hours including writing tests and fixing issues; **unvalidated**, likely ±50%. Calendar time depends on your weekly hours.

| # | Milestone | Scope (summary) | Exit criteria (evidence required) | Est. hours |
|---|---|---|---|---|
| **M0** | Foundation | Repo layout, Django project, React+Vite+TS shell, config via env, lint/format, test runners, CI workflow file, Docker Compose files, security-header baseline, token CSS from design system | Backend and frontend build; empty tests pass; lint clean; Compose file passes `docker compose config` **(you run)** | 12 to 20 |
| **M1** | Auth, RBAC, audit | Login/logout/me, Argon2id, throttling/lockout, 3 roles, permission layer, append-only audit, first-admin setup | AC-AUTH-01..03 tests pass; role×endpoint test table; audit rows written | 20 to 35 |
| **M2** | Parsing core | Event model, auth.log parser, normalization, timezone/year handling, dedup hash, failure records, **fixture library** | Parser unit tests incl. malformed, forged-line (AC-ING-08), burst (AC-ING-07), long-line/ReDoS timing | 20 to 35 |
| **M3** | Upload and ingestion | Upload endpoint, validation, quarantine storage, job queue + worker, status/summary API, upload UI | AC-ING-01..06 tests pass; idempotent re-upload; worker failure handling tested | 20 to 35 |
| **M4** | Events search | Filters, keyword search, sort, pagination, event detail (normalized + raw), events UI | AC-SRCH-01..02 pass; SQL-injection probes; query plans checked on Postgres | 20 to 30 |
| **M5** | Detection and alerts | Rule engine, R1 to R3, rule docs, idempotent alerts, evidence links, lifecycle + history, optimistic concurrency, alerts UI (split panel) | AC-DET-01..07, AC-ALR-01..03 pass; FP/FN scenario tests | 30 to 50 |
| **M6** | Dashboard, rules, audit UI | Real-data dashboard with provenance links, rules pages, audit page, empty/error/loading states, responsive pass | AC-DASH-01..02 pass; states exist; **screenshots reviewed (you supply)** | 25 to 40 |
| **M7** | **MVP checkpoint** | End-to-end scenario run, full test suite, dependency audit, security checklist vs SECURITY_REQUIREMENTS, docs refresh, known-limitations list | All P0 acceptance criteria evidenced or explicitly BLOCKED/FAILED; build passes | 15 to 25 |
| | **P0 total** | | | **≈ 160 to 270** |

### P1 (only after M7 is verified and you approve)
| # | Milestone | Scope | Est. hours |
|---|---|---|---|
| M8 | Investigation | Timeline, correlation view, notes, incidents | 30 to 50 |
| M9 | Export and masking | CSV export (formula-safe), secret masking, retention/deletion | 15 to 25 |
| M10 | Second format and rule admin | Web-server log parser, rule editing UI, user admin | 25 to 40 |

### Mapping to remaining master phases
Phase 10 (visual and functional QA) and Phase 11 (security and performance audit) run after M7 for P0, and again after P1 milestones; Phase 12 (deployment) after Phase 11 findings are handled.

## 4. Timeline scenarios (rough; depends on your answers)
| Weekly hours you can commit | P0 duration (160 to 270 h) |
|---|---|
| 8 h/week | ≈ 20 to 34 weeks |
| 15 h/week | ≈ 11 to 18 weeks |
| 25 h/week | ≈ 6 to 11 weeks |
Note: if my effort estimates are for work I do and your time is mainly review, run Docker and test, the calendar time could be shorter; I can't know without your answers. **You have not yet told me your deadline or weekly time**, so I cannot say whether P0 fits.

## 5. Definition of Done (every task)
Code merged; unit/integration tests written **and executed** with results recorded; lint and type checks clean; build passes; relevant docs updated; modified files listed; no new dependency without justification (SR-DEP-03); security requirements for the area checked; known issues listed.

## 6. Risk register
| Risk | Impact | Mitigation |
|---|---|---|
| Timeline unknown / too short | P0 incomplete | Confirm deadline; cut order in section 1; consider HTMX variant |
| Cannot run Docker/browser in my environment | Unverified UI and deploy | Explicit BLOCKED items; you run commands and share outputs/screenshots |
| Postgres features unverified in my sandbox | Wrong assumptions about queries | Try bundled Postgres in M0; otherwise verify via your Docker; do not claim until run |
| Parser fragility | False detections | Fixture-first development, fuzz/long-line tests |
| Rule tuning without real data | Thresholds arbitrary | Document as defaults; test with generated lab logs |
| Framework version churn | Breakage | Pin versions; upgrade deliberately (Django LTS vs latest: see D-010) |
| Scope creep | Delay | Approval per milestone; P1 gated behind M7 |
| Solo bus-factor | Lost context | Docs kept current; CHANGELOG and DECISION_LOG updated each milestone |

## 7. Approval requested for Phase 09 (explicit)
Approving Phase 08 means approving **only** this roadmap. To begin Phase 09 I need these separate answers:
- **G1:** Roadmap and milestone order (this document).
- **G2:** Technology decisions D-001..D-009, plus D-010 (Django version, see below).
- **G3:** The start of **M0** scope: create the project skeleton and install dependencies in my sandbox.
Each later milestone will ask for its own approval.
