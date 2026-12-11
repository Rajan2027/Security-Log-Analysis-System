# DATA FLOW

**Phase:** 07 | **Status:** DRAFT [PROPOSED]

## 1. Ingestion and detection flow
```
[1] User selects file + log type + timezone + year
      |
[2] Client checks (type, size)  -- convenience only, not trusted
      |
[3] API: authn + role check (Analyst/Admin) + CSRF + rate limit
      |
[4] Server validation: size, extension AND content sniff (text, valid encoding, not binary/archive),
    reject empty; compute SHA-256; generate random storage name; write to quarantine dir
      |
[5] Create `uploads` row (status=queued) + `ingest_jobs` row; audit record; return 202 + upload id
      |
[6] Worker picks job (FOR UPDATE SKIP LOCKED); status=running
      |
[7] Stream file line by line (bounded line length, never executed or evaluated)
      |      each line -> parser(log_type)
      |          ok      -> normalized event (UTC time, fields, raw line, dedup hash)
      |          failure -> parse_failures row (reason, truncated raw line)
      |
[8] Batch insert events: INSERT ... ON CONFLICT (source, dedup_hash) DO NOTHING  -> count duplicates
      |
[9] Detection: for the affected time range, evaluate each enabled rule (parameters from DB)
      |      candidate alerts -> fingerprint -> UPSERT (no duplicates) + alert_events links
      |
[10] Update upload summary (read/parsed/failed/duplicates/alerts), status=done
      |
[11] UI polls /uploads/{id}; shows summary; links to events/alerts
```
Failure at any step: job `failed`, error recorded (no secrets), partial results clearly marked; no silent drops.

## 2. Alert triage flow
```
Analyst opens alert -> API returns alert + rule explanation + params snapshot + triggering events (raw lines, encoded)
Analyst changes status (with version for optimistic concurrency) -> alert updated + alert_history row + audit record
Conflict (someone else changed it) -> 409 with current state
```

## 3. Search flow
```
Filters (URL query) -> validated against allow-list -> parameterized SQL with time range + indexed columns
-> sorted (allow-listed columns) -> paginated (capped size) -> JSON -> UI renders text nodes only
```

## 4. Dashboard flow
```
Time range -> aggregate SQL (COUNT/GROUP BY over events/alerts) -> numbers + provenance (query filter) -> UI
No cached/placeholder values; empty data -> empty state
```

## 5. Export flow (P1)
```
Filters -> server-side query (streamed) -> mask sensitive fields -> neutralize spreadsheet formulas (cells starting with = + - @) -> CSV -> audit record
```

## 6. Data stores and sensitivity
| Store | Content | Sensitivity |
|---|---|---|
| Quarantine files | Original uploaded logs | High (may include usernames, IPs, secrets) |
| `events`, `parse_failures` | Parsed + raw lines | High |
| `alerts`, `incidents`, notes | Analysis | Medium-high |
| `audit_records` | Actions | Medium (integrity-critical) |
| `users` | Hashes, roles | High (credentials) |
