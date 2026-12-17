# DATABASE DESIGN

**Phase:** 07 | **Status:** DRAFT [PROPOSED]. Logical design for PostgreSQL; no schema created.

## 1. Conventions
Primary keys: `bigint` identity (events) / `bigint` or UUID elsewhere. All timestamps `timestamptz` in UTC. IPs stored as `inet`. Text fields length-limited. Foreign keys enforced. Soft-delete not used for audit; hard delete for data-retention requests (audited).

## 2. Tables
### users
id, username (unique, case-insensitive), email (unique), password_hash, role (`admin|analyst|viewer`, CHECK), is_active, failed_login_count, locked_until, last_login_at, created_at.
*Note:* roles kept as a constrained column for the MVP (3 fixed roles); a roles/permissions table is deferred until custom roles are needed.

### log_sources (P1 management; P0 holds a name)
id, name (unique), log_type, description, default_timezone, created_by, created_at.

### uploads
id, source_id FK, uploaded_by FK, original_filename (display only, sanitized), stored_name (random, never user-derived), sha256, size_bytes, log_type, timezone, assumed_year, status (`queued|running|done|failed`), lines_read, lines_parsed, lines_failed, duplicates_skipped, alerts_created, error_message, created_at, started_at, finished_at.
Constraint: unique (sha256, source_id) detects identical re-upload (user told; not silently dropped).

### ingest_jobs
id, upload_id FK, state, attempts, locked_at, last_error, created_at. (Could be merged into uploads; kept separate for retry semantics.)

### events (core table)
id bigint, upload_id FK, source_id FK, line_no, **event_time** timestamptz, ingested_at, source_ip inet NULL, dest_ip inet NULL, username text NULL, hostname text, category, event_type, severity, protocol, port int NULL, process, pid int NULL, message text, **raw_line** text, raw_truncated bool, **dedup_hash** char(64).
Constraints: unique (source_id, dedup_hash); CHECK severity in allowed set; port 0..65535.

### parse_failures
id, upload_id FK, line_no, reason, raw_line (truncated).

### detection_rules
id, key (unique, e.g. `R1_FAILED_LOGIN_THRESHOLD`), name, description, version int, enabled, severity, params jsonb (validated), known_false_positives, known_false_negatives, updated_by, updated_at.

### alerts
id, rule_id FK, rule_version, **fingerprint** (unique), severity, status (`new|acknowledged|in_progress|resolved|false_positive`), title, explanation, params_snapshot jsonb, window_start, window_end, source_ip, username, hostname, event_count, first_event_at, last_event_at, assignee_id FK NULL, version int (optimistic concurrency), created_at, updated_at, resolved_at, resolution_note.
Fingerprint = hash(rule key, grouping key such as source IP, window start) so re-running detection cannot create duplicates.

### alert_events
alert_id FK, event_id FK, PK (alert_id, event_id). Links an alert to the exact triggering events.

### alert_history
id, alert_id FK, actor_id FK, action, from_status, to_status, note, at.

### incidents (P1), incident_alerts, incident_events, investigation_notes (P1)
incident: id, title, status, severity, assignee_id, summary, created_by, created_at, closed_at. incident_alerts (incident_id, alert_id). incident_events (incident_id, event_id, pinned_by, at). notes: id, incident_id/alert_id, author_id, body (plain text), created_at.

### audit_records
id, at, actor_id (nullable for failed logins), actor_username (snapshot), action, object_type, object_id, ip, user_agent, details jsonb (no secrets).
**Append-only:** application DB role has INSERT/SELECT only; no UPDATE/DELETE. (Optional P2: hash-chained records for tamper evidence.)

## 3. Indexes (proposed; confirm with EXPLAIN on realistic data in Phase 10/11)
| Table | Index | Supports |
|---|---|---|
| events | (event_time), (source_ip, event_time), (username, event_time), (hostname, event_time), (severity, event_time), (event_type, event_time), (source_id, event_time), (upload_id) | Filters + time range + detection windows |
| events | unique (source_id, dedup_hash) | Idempotent ingestion |
| events | GIN on `to_tsvector(message)` or `pg_trgm` on message | Keyword search |
| alerts | (status, severity, created_at), unique (fingerprint), (assignee_id), (rule_id) | Queue and filters |
| alert_events | (event_id) | Reverse lookup |
| audit_records | (at), (actor_id, at), (action, at) | Audit review |
Over-indexing slows ingestion; start with the set above and measure.

## 4. Deduplication design (important)
Auth logs have 1-second resolution, and a brute-force burst can legitimately contain **identical lines within the same second**. Hashing only the raw line would wrongly collapse them and undercount failures, weakening detection.
**Design:** `dedup_hash = SHA-256(source_id | raw_line | occurrence_index)`, where occurrence_index counts how many identical lines (same second) have already appeared earlier **in the same file**. Re-uploading the same file reproduces identical hashes (deduplicated); a legitimate burst keeps distinct hashes.
**Known limitation:** overlapping rotated files that start mid-burst may produce different occurrence indices. Documented; covered by tests.

## 5. Retention and deletion
Configurable retention (proposed default 90 days, P2 job); admin deletes an upload → cascades to its events, failures, and alert links (alerts with no remaining evidence flagged/removed); deletion audited. Original files deleted with the upload. Backups: encrypted, access-restricted, same retention considerations (see LOG_DATA_PRIVACY.md).

## 6. Migration and integrity
Versioned migrations, reviewed; runtime DB role cannot alter schema; backups before migrations.

## 7. Open points
Partitioning events by month: not needed at MVP volume; revisit if measured. Single-tenant assumed.


## 8. Changes made while implementing M1 (3 Dec 2026): implementation supersedes the text above
- **users:** implemented as `accounts_user` with username (unique + case-insensitive unique constraint), email (case-insensitive unique), role (CHECK in admin/analyst/viewer), is_active, created_at, last_login, password hash. The planned `failed_login_count` and `locked_until` columns were **not** added; see next point.
- **login_throttles (new table `accounts_loginthrottle`):** key (SHA-256 of the lower-cased submitted username), failures, locked_until, updated_at. Hash-keyed so known/unknown usernames behave identically and no typed secret is stored.
- **audit_records:** `actor_id` is a plain bigint with **no foreign key** (users are never deleted). Append-only is enforced three ways: ORM (save/delete/update raise), a PostgreSQL trigger blocking UPDATE/DELETE/TRUNCATE (migration `audit.0002`), and a runtime role with no UPDATE/DELETE/TRUNCATE privilege. Note: the TRUNCATE trigger means transactional test flushes cannot be used.
- **Runtime role:** `apply_db_grants` creates/refreshes a NOSUPERUSER/NOCREATEDB/NOCREATEROLE role with data access, read-only `django_migrations`, no schema changes. Verified on PostgreSQL 16.15 only so far.


## 9. Changes made while implementing M2 (4 Dec 2026)
- New app `logs` with tables `logs_logsource`, `logs_upload`, `logs_event`, `logs_parsefailure`.
- **events:** added `attributes` (JSON, small parser extras such as source_port, auth_method, DST flags) and `severity`/`port` CHECK constraints; indexes exactly as in section 3 except the full-text/trigram keyword index, which arrives with search (M4). `port` is the destination/service port (usually unknown for SSH); the client's port is `attributes.source_port`. `raw_line` is stored neutralised (control characters escaped).
- **uploads:** added `lines_blank`, `failures_capped`, `year_rollovers`; invariant `lines_read = events_stored + duplicates_skipped + lines_failed`. Unique (source, sha256) detects an identical re-upload (enforced by the upload flow in M3).
- **dedup_hash** includes an in-file occurrence index (D-007); pinned by golden-value tests.
- Verified on PostgreSQL 16.15 including `inet` storage; PostgreSQL 18 verification pending a run in Docker.


## 10. Changes made while implementing M4 (6 Dec 2026)
- **Keyword index:** `ev_msg_trgm_idx`, a GIN trigram index on `UPPER(message)` (extension `pg_trgm`, created by migration `logs.0003`; PostgreSQL only). It matches the SQL that Django's case-insensitive substring filter generates. Building it locks the table against writes while it runs (7.6 s for 1,000,000 rows on the benchmark machine).
- **Statement timeout:** every connection sets `statement_timeout` (default 30 s, `SLA_DB_STATEMENT_TIMEOUT_MS`; 0 for migrations).
- **Measured on 1,000,000 events (PostgreSQL 16.15, 1 CPU, warm cache):** index builds took 0.4 to 2.3 s each (7.6 s for the trigram index); the table is 334 MB before indexes. See the CHANGELOG for query timings and plans.
