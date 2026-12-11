# PROJECT OVERVIEW — Security Log Analysis System

**Phase:** 01 — Project Discovery and Product Understanding
**Status:** IN PROGRESS (awaiting approval)
**Document version:** 0.1 (draft for approval)

---

## 1. Problem Statement

Systems, servers, firewalls and applications constantly emit logs. Each source uses a different format, timestamp style and vocabulary. When something suspicious happens (e.g., repeated failed SSH logins followed by a success), the evidence is scattered across files that are hard to read, search and connect.

**Core problem:** raw security logs are voluminous, inconsistent and unreadable at speed, so suspicious activity is easy to miss and hard to investigate.

## 2. Proposed Solution

A full-stack web application that:

1. **Ingests** security logs (MVP: file upload).
2. **Parses and normalizes** them into one consistent event structure, preserving the raw line.
3. **Detects** suspicious patterns using documented, explainable rules.
4. **Correlates** related events (same IP, user, host, time window).
5. **Raises alerts** with severity and the evidence behind them.
6. **Supports investigation** (timeline, notes, status, audit trail).
7. **Reports** on what actually happened, from real stored data only.

## 3. Honest Scope Statement

This is an academic/portfolio-grade log analysis platform. It is **not** a production SIEM and will **not** claim real-time threat intelligence, enterprise scale or agent-based collection unless those are genuinely built and tested.

## 4. Target Users (to be validated)

| Role | Main needs |
|---|---|
| SOC Analyst | Review alerts, investigate, report |
| Security Administrator | Manage sources, rules, users |
| Security Student / Researcher | Upload sample logs, learn detection and investigation |

## 5. Essential Workflows

1. **Upload → Analyze:** upload a log file → validate → parse → normalize → store → run detection → alerts.
2. **Triage:** open alert queue → filter by severity → read evidence → acknowledge/assign.
3. **Investigate:** open an alert → see related events on a timeline → add notes → resolve with summary.
4. **Search:** filter events by time, IP, user, host, severity, type.
5. **Report:** generate a summary (CSV/PDF) that matches stored records.

## 6. Initial MVP Concept (recommendation)

**Principle:** one reliable end-to-end workflow beats many half-working modules.

| Priority | Capability |
|---|---|
| **P0** | Authentication + basic RBAC; file upload with validation; **one or two log formats** (recommended: Linux `auth.log`, and one of web-server or JSON); parsing/normalization; 3–4 threshold/time-window rules (failed logins, brute force, success after failures); alert list + status workflow; event search/filter/pagination; basic dashboard from real data; audit log |
| **P1** | Event correlation view, investigation workspace (timeline, notes), CSV export, rule enable/disable and threshold editing, sensitive-field masking |
| **P2** | PDF reports, Windows Event Log (CSV/JSON export), syslog format, API ingestion, rule editor UI |
| **P3** | Agent-based collection, live syslog listener, enrichment/GeoIP, search engine, ML anomaly detection |

## 7. Detection Vocabulary (applied throughout the project)

- **Event:** a normalized log record.
- **Detection rule:** documented logic (e.g., ≥5 failed logins from one IP in 5 minutes).
- **Alert:** produced when a rule fires. Means "suspicious indicator", not "attack".
- **Incident:** an analyst-confirmed grouping of related alerts. Never auto-labeled as an attack without evidence.

## 8. Confirmed Requirements vs Assumptions vs Recommendations

### Confirmed (from your master prompt)
- Full-stack cybersecurity web application for log analysis.
- No fabricated metrics or fake functionality.
- Treat uploaded logs as untrusted input; never execute their content.
- Documentation structure and 12-phase approval workflow.
- No code or infrastructure in Phase 01.

### Assumptions (need your confirmation)
- Single developer (you), academic/portfolio project.
- Free/low-cost stack; runs locally (Docker optional).
- Data is sample or self-generated logs from your own lab systems (e.g., a Linux/Kali VM), not third-party data.
- English-language UI; a small number of users.

### Recommendations (not decisions yet)
- Start with Linux authentication logs: realistic, well understood, and ideal for brute-force detection.
- A relational database should be evaluated first; a search engine is likely unnecessary for MVP volumes.
- Synchronous processing may suffice for small files; trade-offs to be assessed in Phase 07.
- No Elasticsearch, Kafka or Redis unless a need is demonstrated.

## 9. Missing Information (essential questions)

1. **Purpose and deadline:** Is this for a college final-year project, a portfolio/CV piece, or both? Is there a submission date or evaluation rubric?
2. **Log sources available:** Which logs can you realistically generate or obtain (Linux auth.log, Windows Event exports, Apache/Nginx, firewall)? Do you have a Kali/Linux VM lab?
3. **Technology preference or constraints:** Any language/framework you must or want to use (e.g., Python/FastAPI, React), and your machine constraints (RAM, Docker, OS)?
4. **Team and time:** Solo, and roughly how many hours per week?

## 10. Unresolved Decisions (deferred to later phases)

- Final user roles and permissions (Phase 03).
- Log formats included in MVP (Phase 03).
- Technology stack and processing model (Phase 07).
- Visual theme: dark vs light (Phase 05).
- Deployment target (Phase 07/12).

## 11. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Scope creep (16 modules listed) | Unfinished project | Strict P0 MVP, defer the rest |
| Weak parsing for varied formats | Wrong detections | Start with 1–2 formats, test with malformed samples |
| High false positives | Low credibility | Document rule limits and false-positive/negative cases |
| Insecure upload handling | The tool itself becomes a vulnerability | Early threat model, strict validation, size limits |
| Overclaiming ("SIEM") | Credibility loss | Use accurate status labels and a known-limitations section |
| No realistic test data | Unverifiable detections | Generate controlled lab logs; document how |

## 12. Status Summary

| Item | Status |
|---|---|
| Problem and solution defined | COMPLETED (draft) |
| Users and workflows identified | COMPLETED (draft, needs validation) |
| MVP concept | COMPLETED (draft, needs approval) |
| Requirements | NOT STARTED |
| Any code, database, or UI | NOT STARTED |

---

**Next:** upon approval, Phase 02 — Market and Competitor Research.
