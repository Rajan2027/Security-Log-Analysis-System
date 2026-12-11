# ACCESS CONTROL MATRIX

**Phase:** 07 | **Status:** DRAFT [PROPOSED]. Roles pending your confirmation (Viewer especially). Enforcement is server-side; test each cell in Phase 10/11.
✔ allowed, ✗ denied, R read-only, S self only.

| Resource / action | Admin | Analyst | Viewer | Anonymous |
|---|---|---|---|---|
| Sign in / out | ✔ | ✔ | ✔ | sign in only |
| View own profile | ✔ | ✔ | ✔ | ✗ |
| Dashboard | ✔ | ✔ | ✔ | ✗ |
| Upload log | ✔ | ✔ | ✗ | ✗ |
| View uploads and parse failures | ✔ | ✔ | R | ✗ |
| Delete upload | ✔ | ✗ | ✗ | ✗ |
| Search/view events | ✔ | ✔ | R | ✗ |
| View alerts | ✔ | ✔ | R | ✗ |
| Change alert status | ✔ | ✔ | ✗ | ✗ |
| Assign alert (P1) | ✔ | ✔ | ✗ | ✗ |
| View rules | ✔ | ✔ | R | ✗ |
| Edit/enable/disable rules (P1) | ✔ | ✗ | ✗ | ✗ |
| Incidents and notes (P1) | ✔ | ✔ | R | ✗ |
| Export CSV (P1) | ✔ | ✔ | ✔ (masked) | ✗ |
| View audit log | ✔ | ✗ | ✗ | ✗ |
| Manage users and roles (P1) | ✔ | ✗ | ✗ | ✗ |
| Platform settings (P2) | ✔ | ✗ | ✗ | ✗ |

Rules: deny by default; no role can edit or delete audit records; the last Admin cannot be removed or demoted; role changes are audited.
