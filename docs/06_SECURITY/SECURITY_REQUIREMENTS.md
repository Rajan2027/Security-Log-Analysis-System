# SECURITY REQUIREMENTS

**Phase:** 07 | **Status:** DRAFT [PROPOSED]. All requirements NOT STARTED. References THREAT_MODEL.md. Use OWASP ASVS (verify current version/levels in Phase 11) as an audit checklist; target roughly Level 1 throughout, Level 2 for authentication, access control and file handling where feasible.

| ID | Requirement |
|---|---|
| **Authentication** | |
| SR-AUTH-01 | Argon2id (or equivalent strong adaptive hash); minimum password length ≥ 12, no composition tricks, check against common passwords |
| SR-AUTH-02 | Login throttling per account and per IP; temporary lockout; identical response for unknown user vs wrong password |
| SR-AUTH-03 | Session cookie: HttpOnly, Secure (when HTTPS), SameSite; session ID rotated on login; idle and absolute timeouts |
| SR-AUTH-04 | Logout and password change invalidate server-side sessions |
| SR-AUTH-05 | CSRF protection on all state-changing requests |
| SR-AUTH-06 | No default credentials; first admin created through a documented setup step |
| **Access control** | |
| SR-AC-01 | Deny by default; authorization checked server-side on every endpoint and object |
| SR-AC-02 | Roles per ACCESS_CONTROL_MATRIX.md; UI hiding is never the control |
| SR-AC-03 | Object IDs validated; no information leaks via 403 vs 404 differences beyond need |
| SR-AC-04 | Role changes Admin-only, audited; last admin cannot be removed |
| **File upload** | |
| SR-UP-01 | Enforce max size at proxy and application; reject empty |
| SR-UP-02 | Allow-list extension **and** validate content (text, encoding); reject archives/binaries |
| SR-UP-03 | Random server-generated storage name; client filename never used in paths |
| SR-UP-04 | Store outside web root, no execute permission, not served directly |
| SR-UP-05 | Content never executed, evaluated, or rendered as HTML |
| **Parsing** | |
| SR-PAR-01 | Treat every field as untrusted text; strip/escape control characters for display |
| SR-PAR-02 | Anchored, bounded patterns; max line length (proposed 8 KB); truncation flagged |
| SR-PAR-03 | Parser resource limits (time, memory); one bad line must not stop the job |
| **Web/API** | |
| SR-WEB-01 | All untrusted data rendered as text; no `dangerouslySetInnerHTML`-style rendering |
| SR-WEB-02 | Strict Content-Security-Policy; X-Content-Type-Options, frame protections, Referrer-Policy, HSTS when HTTPS |
| SR-API-01 | Input validation on every parameter (type, range, length, allow-list) |
| SR-API-02 | Rate limiting and page-size caps; query timeouts |
| SR-API-03 | Consistent error format without internals |
| SR-DB-01 | Parameterized queries only; least-privilege DB role; audit table append-only |
| **Detection** | |
| SR-DET-01 | Rules documented, versioned, parameter-validated; alerts store rule version + parameters |
| SR-DET-02 | Per-rule known false positives/negatives documented |
| SR-DET-03 | Alert volume caps per upload with a visible "capped" notice |
| **Export/reporting** | |
| SR-RPT-01 | CSV formula neutralization; masked sensitive fields; export audited |
| **Audit** | |
| SR-AUD-01 | Log: login success/failure, logout, upload, delete, alert status/assignment, role/user changes, rule changes, exports |
| SR-AUD-02 | Audit records immutable to app role; no secrets in details |
| **Privacy** | |
| SR-PRV-01..05 | See LOG_DATA_PRIVACY.md (masking, retention, deletion, backups, no secrets in logs/reports) |
| **Dependencies** | |
| SR-DEP-01 | Lockfiles committed; versions pinned; upgrades tested |
| SR-DEP-02 | Dependency vulnerability scan before each release and in CI |
| SR-DEP-03 | New dependency requires justification (maintenance, license, need) |
| **Configuration** | |
| SR-CFG-01 | Debug off by default in production configuration |
| SR-CFG-02 | Secrets only from environment/secret store; none in repo or images |
| SR-CFG-03 | DB not exposed outside the container network; CORS restricted to known origin |
| SR-CFG-04 | HTTPS required outside local development |
| SR-CFG-05 | Containers run as non-root with minimal images |
