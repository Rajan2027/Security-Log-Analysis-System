# FEATURE PRIORITY

**Phase:** 03 | **Status:** DRAFT [PROPOSED]

Principle: one reliable end-to-end workflow (upload → parse → detect → alert → search) before anything else.

| Module (from master prompt) | Priority | MVP content |
|---|---|---|
| 1 Authentication and User Management | **P0** | Login, 3 roles, lockout; user admin is P1 |
| 2 Security Dashboard | **P0** | Real-data metrics only |
| 3 Log Ingestion | **P0** | File upload, auth.log |
| 4 Log Management | P1 | List uploads, delete |
| 5 Parsing and Normalization | **P0** | auth.log parser, dedup, failures recorded |
| 6 Security Event Analysis | **P0** | Runs the rules |
| 7 Detection Rules | **P0** (3 rules) / P1 (editing) | Documented R1–R3 |
| 8 Event Correlation | P1 | Explained, by IP/user/window |
| 9 Alert Management | **P0** | Queue, detail, status; assignment P1 |
| 10 Incident Investigation | P1 | Timeline, notes, incidents |
| 11 Search and Filtering | **P0** | All filters, pagination |
| 12 Security Reports | P1 (CSV) / P2 (PDF) | |
| 13 Log Source Management | P1 | |
| 14 System Monitoring | P1 | Only measured indicators |
| 15 Audit History | **P0** | Append-only |
| 16 Platform Configuration | P2 | |

## Suggested build order (to be finalized in Phase 08)
1. Auth + RBAC skeleton, audit log
2. Upload + validation + auth.log parser (with test fixtures)
3. Event store + search/filter
4. Rules R1–R3 + alerts + lifecycle
5. Dashboard from real data
6. **MVP checkpoint: verify end-to-end with tests**
7. P1: investigation timeline, notes, CSV, second format

## Deliberately deferred
ML, threat intel, agents, live syslog, search engine, PDF, rule editor UI.
