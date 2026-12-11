# TECH STACK DECISIONS

**Phase:** 07 | **Status:** DRAFT [PROPOSED], nothing installed. Researched 2 Dec 2026.
**Evidence tags:** **[Web]** retrieved this session; **[Background]** general knowledge, verify at build time. Exact versions are deliberately *not* fixed here: pin them in Phase 09 after checking current releases and advisories.

## 0. Selection criteria
Free/low-cost; solo-maintainable; security features built in rather than hand-written; testable; few moving parts; Docker-reproducible.
**Note:** your answers on hardware, existing framework experience and deadline are still missing. If they contradict a choice below, the choice changes.

## D1. Backend framework
| | **Django + Django REST Framework** (recommended) | FastAPI | Flask |
|---|---|---|---|
| Why suitable | Auth, sessions, CSRF protection, password hashing, ORM with parameterized queries, migrations and an admin site ship in the box **[Background]** | Typed, fast, auto-generated OpenAPI docs **[Background]** | Minimal, flexible |
| Advantages | Less hand-written security code; mature; one coherent system | Async I/O, clean API definitions | Small learning curve |
| Disadvantages | Heavier; DRF serializers add boilerplate | You assemble auth, sessions, CSRF, RBAC and migrations yourself. FastAPI is still pre-1.0 with frequent minor releases, and one downstream project documented a break from a minor bump **[Web]** → pin and test upgrades | Most security parts are hand-assembled |
| Ops complexity | Low-medium | Low-medium | Low |
| Cost | Free (BSD) | Free (MIT) | Free (BSD) |
**Recommendation:** Django. For a security product built by one person, fewer hand-rolled security components is the strongest argument. **FastAPI is a legitimate alternative** if you prefer it; the architecture below does not change. *Decision needed.*

## D2. Frontend
| Choice | Notes |
|---|---|
| **React + TypeScript + Vite** (recommended) | Master prompt's candidate; large ecosystem; typed API client reduces runtime errors. Cost: separate build and a second codebase |
| Alternative: Django templates + HTMX | Far fewer moving parts, smaller XSS surface; weaker for dense interactive tables, split panels and timeline |
**Supporting libraries (proposed):** React Router (routing); **TanStack Query** (server state/caching); **TanStack Table** (sortable, accessible tables); **react-hook-form + zod** (form validation); **Recharts** (SVG charts, pairs with required text alternatives); CSS custom properties + CSS Modules for the token system (no heavy UI kit, avoids generic look); Vitest + React Testing Library + Playwright for tests. All free/open-source **[Background]**; verify licenses and maintenance status at install.
Global state library: **not needed** (server state in TanStack Query, UI state local).

## D3. Authentication approach
Server-side **session cookie** (HttpOnly, Secure, SameSite) + CSRF token, **Argon2id** password hashing (via Django's supported hasher) **[Background]**. JWTs in browser storage rejected: exposure to XSS and no benefit for a single-origin app. MFA = P2.

## D4. Database
| | **PostgreSQL** (recommended) | SQLite | MySQL/MariaDB |
|---|---|---|---|
| Fit | Strong indexing, full-text and trigram search, `inet` type, JSONB, `INSERT … ON CONFLICT` for idempotent ingestion, row-level DB roles | Zero setup, but write concurrency and `inet`/FTS limits | Capable; fewer features we use |
| Ops | One container | None | One container |
| Cost | Free | Free | Free |
**Version [Web]:** PostgreSQL 18 is the current stable release, supported until Nov 2030; PostgreSQL 14 reaches end of life on Nov 12, 2026 (so avoid it). One source lists PostgreSQL 19 as release-candidate stage in Oct 2026; **verify GA status**, but 18 is the conservative choice. Use the current 18.x minor at build time.

## D5. Is a relational DB enough, or do we need a search engine?
**Recommendation: PostgreSQL only for the MVP.** Indexed columns + time-range filters + full-text (`tsvector`/GIN) or `pg_trgm` keyword search covers the P0 filters at the expected volume (tens to low hundreds of thousands of events; unmeasured).
**Elasticsearch/OpenSearch:** not justified now. Cost: a JVM service with significant RAM, extra security hardening, data sync, a second query language. **Revisit when:** measured search latency exceeds targets at realistic volume (e.g., > ~5 to 10M events, a proposal), or ranking/aggregation needs outgrow SQL. Decision logged with its trigger.

## D6. Background processing
Ingestion is long-running, so it must not block web requests.
| | **PostgreSQL-backed job queue** (recommended) | Celery + Redis | Synchronous in request |
|---|---|---|---|
| Ops | Worker process, no new infra | Adds Redis/RabbitMQ + Celery config | None |
| Trade-off | Modest throughput, plenty for MVP | Robust, more to secure/operate | Simple but times out, blocks UI, fragile for 10 MB |
Use a small worker with `SELECT … FOR UPDATE SKIP LOCKED` or a Postgres-based queue library (evaluate at build time; do not add Redis/Celery). **Redis and Kafka: not adopted.** Revisit only if multi-worker throughput is measured as insufficient.

## D7. Containers and tooling
Docker + Docker Compose (db, app, worker, static/reverse proxy) for reproducible setup; local non-Docker run documented as fallback if your machine is constrained. CI: GitHub Actions free tier (tests, lint, dependency audit) **[Background]**. Backend tests: pytest. Linting: ruff, ESLint. Dependency review: pip-audit/`npm audit`, lockfiles committed, review new dependencies before adding.

## D8. Hosting
Local/Docker for development and demo. Optional later: a small VPS or free-tier host with TLS behind a reverse proxy. No paid service is required.

## Summary
| Layer | Choice | Cost | Status |
|---|---|---|---|
| Backend | Django + DRF (FastAPI alt.) | Free | Needs your approval |
| Frontend | React + TS + Vite | Free | Needs your approval |
| DB | PostgreSQL 18.x | Free | Proposed |
| Search | None (Postgres FTS) | n/a | Proposed |
| Jobs | Postgres-backed worker | Free | Proposed |
| Infra | Docker Compose | Free | Proposed |
