# DATABASE ERD

**Phase:** 07 | **Status:** DRAFT [PROPOSED]. Mermaid source (renders in GitHub, many Markdown viewers and mermaid.live; not rendered/verified here).

```mermaid
erDiagram
    USERS ||--o{ UPLOADS : "uploaded_by"
    LOG_SOURCES ||--o{ UPLOADS : "source"
    UPLOADS ||--o{ EVENTS : "produces"
    UPLOADS ||--o{ PARSE_FAILURES : "records"
    UPLOADS ||--|| INGEST_JOBS : "processed_by"
    LOG_SOURCES ||--o{ EVENTS : "origin"
    DETECTION_RULES ||--o{ ALERTS : "triggers"
    ALERTS ||--o{ ALERT_EVENTS : "evidence"
    EVENTS ||--o{ ALERT_EVENTS : "evidence_for"
    ALERTS ||--o{ ALERT_HISTORY : "history"
    USERS ||--o{ ALERT_HISTORY : "actor"
    USERS ||--o{ ALERTS : "assignee"
    INCIDENTS ||--o{ INCIDENT_ALERTS : "groups"
    ALERTS ||--o{ INCIDENT_ALERTS : "grouped_in"
    INCIDENTS ||--o{ INCIDENT_EVENTS : "evidence"
    EVENTS ||--o{ INCIDENT_EVENTS : "pinned_in"
    INCIDENTS ||--o{ INVESTIGATION_NOTES : "notes"
    USERS ||--o{ INVESTIGATION_NOTES : "author"
    USERS ||--o{ AUDIT_RECORDS : "actor"
```

Key attributes appear in DATABASE_DESIGN.md. P1 tables: INCIDENTS, INCIDENT_ALERTS, INCIDENT_EVENTS, INVESTIGATION_NOTES, and full LOG_SOURCES management.
