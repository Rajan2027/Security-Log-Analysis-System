# SYSTEM ARCHITECTURE

**Phase:** 07 | **Status:** DRAFT [PROPOSED]. Design only; nothing implemented.

## 1. Style
A **modular monolith**: one backend codebase split into clear modules, one worker process using the same code, one PostgreSQL database, one React single-page app. Chosen because it is the simplest architecture that supports the MVP, can be understood and tested by one developer, and still allows modules to be split later if a need is demonstrated. Microservices are rejected: operational overhead without benefit at this scale.

## 2. Component diagram
```
                         Browser (React SPA)
                                |  HTTPS, JSON, session cookie + CSRF token
                                v
                +-------------------------------+
                |  Reverse proxy / static files |   TLS, security headers, size limits
                +---------------+---------------+
                                |
                +---------------v---------------+
                |      Backend web app (API)    |   authn/z, validation, rate limiting
                |  accounts | audit | uploads   |
                |  events | alerts | rules      |
                |  investigations | reports     |
                +-------+---------------+-------+
                        |               |
            enqueue job |               | SQL (parameterized)
                        v               v
                +---------------+  +-----------------------+
                |  Worker       |  |   PostgreSQL          |
                |  parse ->     +->|  events, alerts,      |
                |  normalize -> |  |  rules, audit, jobs   |
                |  detect       |  +-----------------------+
                +-------+-------+
                        |
                        v
               Quarantined upload store (local volume, not web-served)
```

## 3. Trust boundaries
1. **Internet/user → proxy:** all input untrusted.
2. **Uploaded file → worker:** file *content* is attacker-controlled data, parsed in a bounded, non-executing way.
3. **App → database:** app uses a least-privilege DB role (no schema changes at runtime; **no UPDATE/DELETE on audit table**).
4. **Worker ↔ upload store:** separate directory, no execute permission, not served by the web server.

## 4. Modules and dependency direction
```
accounts ---> (used by all for identity/roles)
audit    <--- written by all modules (append-only API)
uploads  --> ingestion jobs --> parsing --> events
events   --> detection --> alerts --> investigations
alerts/events --> reporting (read-only)
api (HTTP layer) --> calls service layer of each module
```
Rules: dependencies point one way (no cycles); HTTP handlers contain no business logic; parsers and rules are pure functions over data (easy to unit test); modules talk through service functions, not each other's tables.

| Module | Responsibility | Pri |
|---|---|---|
| accounts | users, roles, sessions, lockout | P0 |
| audit | append-only audit records | P0 |
| uploads | validation, storage, job creation | P0 |
| parsing | format parsers (auth.log first), normalization, dedup hash | P0 |
| events | storage, search/filter queries | P0 |
| detection | rule engine, rule config/versioning | P0 |
| alerts | lifecycle, history, assignment | P0 |
| dashboard | aggregate queries (real data only) | P0 |
| investigations | incidents, notes, timeline | P1 |
| reporting | CSV export (masked, injection-safe) | P1 |

## 5. Extensibility seams
- **Parser interface:** `parse(line, context) -> Event | ParseFailure`; registered by log type. New formats = new parser + fixtures + tests.
- **Rule interface:** `evaluate(events, params) -> [AlertCandidate]`; each rule is documented, versioned, parameterized.
- **Format/rule registries** keep the core unchanged when adding sources (P1/P2).

## 6. Synchronous vs asynchronous processing
| | Sync in request | **Async worker (chosen)** |
|---|---|---|
| Complexity | Lowest | Moderate (job states, retries) |
| UX for 10 MB file | Timeouts, frozen UI | Progress/status, result summary |
| Failure handling | Request dies midway | Job retried/marked failed, partial results reported |
| Security | Parser runs in web process | Parser isolated in worker, can be resource-limited |
Chosen: async; the upload request returns quickly with an upload ID, UI polls status. Job states: `queued → running → done | failed`.

## 7. Cross-cutting design
- **Idempotency:** re-processing a file or re-running detection must not duplicate events or alerts (unique keys, see DATABASE_DESIGN).
- **Time:** all stored in UTC; original timezone/year context kept on the upload record.
- **Errors:** structured error responses, no stack traces to clients; server-side logging without secrets.
- **Observability (P1):** application logs, job metrics measured from real data; no fabricated health indicators.
- **Configuration:** environment variables / secret store; no secrets in repo or image.
- **Resource limits:** max file size, max line length (proposed 8 KB), max alerts per upload, page-size cap, rate limits.

## 8. Deployment topology (MVP)
Docker Compose: `db` (PostgreSQL, volume), `app` (API), `worker`, `web` (reverse proxy + built frontend). DB port not exposed to host. Details in Phase 12 documents.

## 9. Risks
Django + React means two toolchains; worker adds job-state bugs; detection correctness depends on parser correctness. Mitigated by tests (Phase 08/09) and the MVP checkpoint.
