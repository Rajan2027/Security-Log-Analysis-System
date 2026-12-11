# SOFTWARE REQUIREMENTS SPECIFICATION (SRS) — Security Log Analysis System

**Phase:** 03 | **Version:** 0.1 DRAFT | **Status:** IN PROGRESS (awaiting approval)

> Requirements marked **[CONFIRMED]** come from your master prompt. Those marked **[PROPOSED]** are my recommendations and become binding only after you approve them. Open items are in section 10.

## 1. Introduction
### 1.1 Purpose
Define what the Security Log Analysis System must do, for whom, and how completion will be verified.
### 1.2 Product positioning [PROPOSED, from Phase 02]
A lightweight, explainable log analysis and investigation workspace for learners and small teams. Not a production SIEM; no claims of real-time threat intelligence, enterprise scale or agent collection.
### 1.3 Definitions
- **Event:** one normalized log record. **Rule:** documented detection logic. **Alert:** a rule firing (a *suspicious indicator*, not a confirmed attack). **Incident:** an analyst-confirmed grouping of related alerts.

## 2. Scope
### 2.1 In scope for MVP (P0) [PROPOSED]
Authentication and RBAC; validated file upload; Linux `auth.log` parsing and normalization; three documented detection rules; alert queue and lifecycle; event search and filtering; data-derived dashboard; audit log.
### 2.2 P1 (after MVP verified)
Event correlation view, investigation workspace (timeline, notes, incidents), CSV export, rule enable/disable and threshold editing, second log format (web-server access log), sensitive-field masking, log source management.
### 2.3 P2 / P3 (not committed)
PDF reports, Windows Event Log exports, syslog format, API ingestion, rule editor UI (P2). Agents, live syslog listener, enrichment, dedicated search engine, ML (P3).
### 2.4 Explicitly out of scope
Real-time streaming, active response/blocking, threat-intelligence feeds, multi-tenant SaaS, compliance certification, any scanning or attack functionality.

## 3. Users and Roles [PROPOSED]
| Role | Permissions summary |
|---|---|
| **Admin** | All Analyst rights + manage users, log sources, rules, settings, delete data, view full audit log |
| **Analyst** | Upload logs, view events, triage/assign/resolve alerts, investigate, export |
| **Viewer** | Read-only dashboard, alerts and events (no upload, no status changes) |

Security students/researchers use the Analyst role. Full matrix in ACCESS_CONTROL_MATRIX.md (Phase 07).

## 4. Operating Environment and Constraints
- **[CONFIRMED]** Web application; free/low-cost stack preferred; uploaded logs are untrusted input; no fabricated metrics.
- **[PROPOSED]** Runs locally on a developer laptop; relational database only for MVP; single-node deployment.
- **Unknown:** your hardware, OS, preferred language/framework (see section 10).

## 5. Log Formats for MVP [PROPOSED]
| Format | Priority | Notes |
|---|---|---|
| Linux auth log (`/var/log/auth.log`, syslog-style) | **P0** | Timestamps lack year and timezone → upload form must capture them |
| Web-server access log (Apache/Nginx combined) | P1 | |
| Generic JSON-lines / CSV with field mapping | P1 | |
| Windows Event Log (exported CSV/JSON) | P2 | |
| Syslog over network, API ingestion | P2/P3 | |

A source is listed as "supported" only after its ingestion is implemented **and** tested.

## 6. Data Requirements (summary)
Entities: User, Role, LogSource, RawLog, NormalizedEvent, DetectionRule, Alert, Incident, InvestigationNote, AuditRecord. Normalized event fields: id, timestamp (UTC), source IP, destination IP, username, hostname, category, type, severity, protocol, port, process, message, raw line reference, source id. Raw lines are preserved. Detailed design in Phase 07.

## 7. Requirement Documents
- Functional: FUNCTIONAL_REQUIREMENTS.md
- Non-functional: NON_FUNCTIONAL_REQUIREMENTS.md
- Priorities: FEATURE_PRIORITY.md
- Acceptance: ACCEPTANCE_CRITERIA.md

## 8. Assumptions [PROPOSED, to confirm]
A1 Solo developer, academic/portfolio project. A2 Test data is self-generated or public sample logs from systems you own or are permitted to use. A3 Small data volumes (tens of thousands of events per file). A4 English UI. A5 Local deployment first.

## 9. Risks
Scope creep; parser fragility; false positives; insecure upload handling; overclaiming. Mitigations in PROJECT_OVERVIEW.md and NON_FUNCTIONAL_REQUIREMENTS.md.

## 10. Open Questions (blocking items marked ★)
1. ★ Purpose and deadline (final-year project, CV piece, both)? Affects how much P1 fits.
2. ★ Which logs can you actually generate or obtain (auth.log from a Linux/Kali VM)?
3. ★ Technology constraints and machine limits.
4. Weekly time available.
5. Confirm the three roles (Admin, Analyst, Viewer).
6. Confirm default rule thresholds (section 3 of FUNCTIONAL_REQUIREMENTS.md).
