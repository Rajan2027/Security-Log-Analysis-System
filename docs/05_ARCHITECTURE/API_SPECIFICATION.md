# API SPECIFICATION (design)

**Phase:** 07 | **Status:** DRAFT [PROPOSED]. Endpoints are a design, **not implemented**; the final contract will be generated/validated from code in Phase 09.

## 1. Conventions
- Base path `/api/v1`, JSON, UTF-8. Session cookie auth; state-changing requests require a CSRF token header.
- **Roles:** A = Admin, N = Analyst, V = Viewer. Authorization enforced server-side per endpoint.
- **Errors:** `{"error": {"code": "...", "message": "...", "fields": {...}}}` with correct HTTP status (400 validation, 401, 403, 404, 409 conflict, 413 too large, 415 unsupported type, 429 rate limit). No stack traces or internals.
- **Pagination:** `?page=&page_size=` (max 100); responses include `count`, `page`, `page_size`, `results`. Revisit keyset pagination if deep paging is slow (measure).
- **Filtering/sorting:** only allow-listed fields; invalid values rejected, never concatenated into SQL.
- **Time:** ISO-8601 UTC.
- **Concurrency:** mutable alerts carry `version`; updates send it, mismatch → 409.
- **Rate limits (proposed):** login and upload endpoints strictest.

## 2. Endpoints
### Auth
| Method | Path | Roles | Purpose | Pri |
|---|---|---|---|---|
| POST | /auth/login | public (throttled) | Start session; generic failure message | P0 |
| POST | /auth/logout | any | End session | P0 |
| GET | /auth/me | any | Current user + role | P0 |

### Uploads
| Method | Path | Roles | Purpose | Pri |
|---|---|---|---|---|
| POST | /uploads | A, N | Multipart: file, log_type, source_name, timezone, assumed_year → 202 + upload id | P0 |
| GET | /uploads | A, N, V | List uploads + status/summary | P0 |
| GET | /uploads/{id} | A, N, V | Status, counts, error | P0 |
| GET | /uploads/{id}/failures | A, N, V | Parse failures (encoded text) | P0 |
| DELETE | /uploads/{id} | A | Delete upload + derived data (audited) | P1 |

### Events
| Method | Path | Roles | Purpose | Pri |
|---|---|---|---|---|
| GET | /events | A, N, V | Filters: from, to, severity, source_ip, username, hostname, event_type, source, q, ordering | P0 |
| GET | /events/{id} | A, N, V | Normalized + raw, related alert ids | P0 |

### Alerts
| Method | Path | Roles | Purpose | Pri |
|---|---|---|---|---|
| GET | /alerts | A, N, V | Filters: severity, status, rule, assignee, from, to, q | P0 |
| GET | /alerts/{id} | A, N, V | Detail: explanation, params, evidence events | P0 |
| POST | /alerts/{id}/status | A, N | Change status (with `version`, note) | P0 |
| POST | /alerts/{id}/assign | A, N | Assign user | P1 |
| GET | /alerts/{id}/history | A, N, V | Change history | P0 |
| GET | /alerts/{id}/timeline | A, N, V | Surrounding events (same IP/user/host) | P1 |

### Rules
| Method | Path | Roles | Purpose | Pri |
|---|---|---|---|---|
| GET | /rules, /rules/{id} | A, N, V | Rule docs, parameters, known FP/FN | P0 |
| PATCH | /rules/{id} | A | Enable/disable, edit validated params (audited, versioned) | P1 |

### Dashboard
| Method | Path | Roles | Purpose | Pri |
|---|---|---|---|---|
| GET | /dashboard/summary?from=&to= | A, N, V | Aggregates + the filter that reproduces each number | P0 |

### Incidents (P1)
`GET/POST /incidents`, `GET/PATCH /incidents/{id}`, `POST /incidents/{id}/alerts`, `POST /incidents/{id}/events`, `GET/POST /incidents/{id}/notes` (A, N write; V read).

### Exports (P1)
`GET /exports/events.csv`, `GET /exports/alerts.csv` (A, N, V masked): streamed; formula-neutralized; audited.

### Admin
| Method | Path | Roles | Purpose | Pri |
|---|---|---|---|---|
| GET | /audit | A | Filterable audit log | P0 |
| GET/POST | /users | A | List/create users | P1 |
| PATCH | /users/{id} | A | Role/active; cannot remove last admin | P1 |

## 3. Request validation highlights
Upload: file size limit; content check; `log_type` from allow-list; `timezone` valid IANA name; `assumed_year` sane range; filename ignored for storage. Search: dates parsed strictly, IPs validated as IP/CIDR, `q` length-limited.

## 4. Documentation
OpenAPI schema generated from code in Phase 09 and compared against this document; differences reported.


## 5. As implemented in M1 (3 Dec 2026)
| Method | Path | Notes |
|---|---|---|
| GET | /auth/csrf/ | Public. Sets the `csrftoken` cookie; the SPA echoes it in the `X-CSRFToken` header |
| POST | /auth/login/ | Public, CSRF-protected, rate-limited (proposed 10/min per client IP). Body `{username, password}` (password max 256 chars). 200 `{user}`; 401 `invalid_credentials` (identical for unknown user and wrong password); 429 `locked` with `Retry-After` after 5 failures in 15 min (identical for unknown users); 429 `rate_limited`; 400 `validation_error` |
| POST | /auth/logout/ | Any role; 204; session destroyed; audited |
| GET | /auth/me/ | Any role; `{user: {id, username, email, role}}` |
| GET | /audit/ | Admin only. Filters: `action`, `actor` (case-insensitive exact), `from`, `to` (ISO-8601); `page`, `page_size` (max 100) |
| GET | /health/live/ | Public. Process liveness only (does not check dependencies) |
Error codes in use: `validation_error`, `not_authenticated` (401, with `WWW-Authenticate`), `permission_denied` (403), `not_found`, `rate_limited`, `locked`, `invalid_credentials`, `method_not_allowed`, `bad_request`, `unsupported_media_type`.


## 6. Upload endpoints as implemented in M3 (6 Dec 2026)
| Method | Path | Roles | Notes |
|---|---|---|---|
| POST | /uploads/ | Admin, Analyst | `multipart/form-data`: `file`, `log_type` (`auth_log`), `source_name` (1-100 chars; created if new), `timezone` (IANA name), `assumed_year` (1990 to next year). Returns **202** with the upload (status `queued`). Rate limit (proposed): 30/hour per user |
| GET | /uploads/ | any role | Newest first; `?status=queued|running|done|failed`; `page`, `page_size` (max 100) |
| GET | /uploads/{id}/ | any role | Counters, `lines_parsed`, `warnings`, `error_message`, timestamps |
| GET | /uploads/{id}/failures/ | any role | Paginated failed lines: `line_no`, `reason`, `raw_line` (escaped text) |
Upload errors (standard body `{"error": {"code", "message", "fields?", "details?"}}`):
| Status | code | When |
|---|---|---|
| 400 | `empty_file`, `validation_error` | Empty file; bad log type, time zone, year, source name or missing file |
| 409 | `duplicate_upload` | Same SHA-256 already uploaded for this source (`details.existing_upload_id`) |
| 411 | `length_required` | No Content-Length |
| 413 | `file_too_large` | Over the limit (nginx itself answers with an HTML 413 above 12 MB) |
| 415 | `unsupported_file_type`, `archive_not_supported`, `not_text` | Name or content not accepted |
| 429 | `rate_limited` | Too many uploads |
Processing is asynchronous: the response means "stored and queued", not "parsed". Poll `GET /uploads/{id}/` until `status` is `done` or `failed`. Not yet implemented: deleting an upload (P1).


## 7. Event search as implemented in M4 (6 Dec 2026)
| Method | Path | Roles | Notes |
|---|---|---|---|
| GET | /events/ | any role | Search. Parameters below. Returns `count`, `page`, `page_size`, `window_limit` (10,000) and `results` |
| GET | /events/{id}/ | any role | Full event: parsed fields, `raw_line` (escaped text), `attributes`, `upload {id, original_filename}`, `source_name` |
| GET | /events/facets/ | any role | Static lists for the search form: severities, event types (with category and event severity) and log sources |
Search parameters (all optional; **unknown parameters are rejected with 400 `unknown_parameter`**):
| Parameter | Meaning |
|---|---|
| `from`, `to` | ISO 8601 time range, **inclusive at both ends**; no offset means UTC |
| `severity` | repeat for several (`info`, `low`, `medium`, `high`, `critical`) |
| `source_ip` | one address (IPv4 or IPv6) or a network such as `203.0.113.0/24` (networks need PostgreSQL) |
| `username`, `hostname` | exact match |
| `event_type` | repeat for several; values listed by `/events/facets/` |
| `source`, `upload` | log source id, upload id |
| `q` | substring of the message, 3 to 200 characters, not case-sensitive; `%` and `_` are literal |
| `ordering` | `event_time`, `source_ip`, `username`, `hostname`, `event_type`, `severity`, each optionally prefixed with `-`; default `-event_time`; severity sorts by rank; ties are broken by id |
| `page`, `page_size` | `page_size` at most 100; `page * page_size` may not exceed 10,000 (400 `result_window_too_large`); a page past the end is 404 |
List items omit `raw_line` and `attributes`, and show at most 300 characters of the message (`message_truncated` says when it was cut).
Errors: 400 `validation_error` (with `fields`), `unknown_parameter`, `cidr_not_supported`, `result_window_too_large`; 404 `not_found`; 503 `query_timeout` (a statement ran longer than 30 s and was cancelled).
