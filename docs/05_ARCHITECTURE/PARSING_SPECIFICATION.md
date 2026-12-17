# PARSING SPECIFICATION (log processing methodology)

**Phase:** 09, milestone M2 | **Status:** IMPLEMENTED and tested for **Linux authentication logs only**. All other log types: NOT STARTED. Nothing here is claimed for formats that have no parser.

## 1. Pipeline
`bytes -> lines (LF only, 8 KiB cap) -> neutralise -> parse -> normalise -> de-duplicate key -> batch insert`, all inside one database transaction per file. A file either completes or leaves nothing behind.

Invariant checked by tests: `lines_read = events_stored + duplicates_skipped + lines_failed`. Blank lines are counted separately (`lines_blank`). Nothing is silently dropped.

## 2. Input rules (untrusted data)
| Rule | Reason |
|---|---|
| Lines split on LF only; trailing CR removed | Splitting on U+2028, U+0085 etc. would let an attacker forge extra log lines |
| Max 8192 bytes per line; longer lines are cut, flagged `raw_truncated`, remainder skipped in bounded reads | Memory and CPU bounds |
| A UTF-8 byte-order mark at the start of the file is ignored |
| Invalid UTF-8 becomes visible `\xNN` escapes | Evidence kept, nothing lost or crashing |
| Control characters, DEL, C1 controls, bidi overrides, zero-width and line/paragraph separators are replaced with visible escapes (`\x1b`, `\u202e`) before parsing and storage | No terminal-escape or display-spoofing attacks; NUL cannot be stored in PostgreSQL text |
| Markup, SQL and spreadsheet-formula text is kept verbatim as data | Defence is output encoding, parameterised queries and CSV neutralisation, not "cleaning" |
Known ambiguity: a log that literally contains the text `\x1b` looks the same as an escaped ESC character.

## 3. Supported envelopes
1. **Traditional syslog:** `Dec  4 05:12:01 host proc[pid]: message`. No year or timezone: both come from the upload settings.
2. **ISO 8601:** `2026-12-04T05:12:01.123456+00:00 host proc[pid]: message` (offset, `Z`, or none = upload timezone). Fractions beyond 6 digits are truncated.
Anything else (for example a leading `<13>` priority, RFC 5424 structured data, journald exports) is a parse failure `unrecognized_envelope`. A tag-less line such as `last message repeated 3 times` is accepted.

## 4. Time handling
- Stored as UTC. Traditional timestamps use the upload's IANA timezone and assumed year.
- **Year rollover:** lines must be chronological. If the month falls back by 6 or more months (Dec to Jan), the year advances; this is reported as `year_rollovers`. Small out-of-order movements never advance it. If the assumed year is wrong, every timestamp is wrong.
- **DST:** a local time that never existed (spring forward) or occurred twice (fall back) is stored with the first interpretation and flagged `attributes.timestamp_dst_issue = nonexistent | ambiguous`.
- Invalid dates (`Feb 30`, hour 25), unknown month names (non-English), or a missing year give `invalid_timestamp` / `year_required`.

## 5. Event types
Severity here is the severity of the EVENT. Alert severity comes from detection rules (M5).
| event_type | category | severity | Fields extracted |
|---|---|---|---|
| auth.failed_password | authentication | low | username, source_ip, attributes: invalid_user, source_port |
| auth.failed_publickey | authentication | low | same |
| auth.invalid_user | authentication | low | username, source_ip |
| auth.pam_failure | authentication | low | username (`user=`), source_ip (`rhost=`) |
| auth.login_success | authentication | info | username, source_ip, auth_method |
| session.opened / session.closed | session | info | username, uid, pam_service |
| privilege.sudo_command | privilege | info | invoking user, target_user, command (500), cwd (300), tty |
| privilege.sudo_auth_failure | privilege | low | user, attempts |
| privilege.sudo_denied | privilege | low | user (not in sudoers / not allowed) |
| connection.closed / disconnected / disconnect_received | network | info | username (if logged), source_ip, preauth |
| log.repeated_message | system | info | repeat_count |
| log.unclassified | other | info | message kept verbatim |
Recognised processes: `sshd` (including `sshd-session`), `sudo`, and PAM messages from any process.

`port` in the schema means the destination/service port, which SSH log lines do not contain; the client's source port is stored as `attributes.source_port`.

## 6. Anti-forgery rules
Attackers choose usernames, so a username may contain text that imitates other fields. For messages ending in `from <ip> port <n>`, the endpoint is taken from the END of the message, trying the **latest** " from " candidate first and requiring an exact end-anchored match. Result: `Failed password for invalid user x from 10.0.0.1 port 1 ssh2 from 203.0.113.9 port 5555 ssh2` is attributed to 203.0.113.9 with username `x from 10.0.0.1 port 1 ssh2`. For sudo lines the command is everything after the first ` ; COMMAND=`.
A recognised message whose end cannot be parsed still becomes an event flagged `fields_not_extracted`, so breaking the format cannot hide a failed login (it is counted by user/time but has no address).

## 7. De-duplication
`dedup_hash = SHA-256(source_id, occurrence_index, neutralised_raw_line)`. The occurrence index counts identical lines earlier in the same file, so a burst of identical lines in one second is kept (AC-ING-07) while re-uploading a file adds nothing (AC-ING-04). Scope is per log source: identical content in another source is kept. The function is pinned by golden-value tests. **Limitation:** two overlapping files (for example rotated logs that start mid-burst) can number the same line differently and keep one extra copy.

## 8. Failures
Reasons: `unrecognized_envelope`, `invalid_timestamp`, `year_required`, `parser_error` (unexpected exception, never stops the file). At most 1000 failure rows are stored per upload (`failures_capped`); counts remain exact.

## 9. Known limitations (false negatives to document in rules, M5)
- Only the formats in section 3; localised month names, RFC 5424, journald and Windows logs are not parsed.
- `last message repeated N times` means N events are absent from the file; counts are understated by that amount.
- Hostnames in place of addresses (sshd `UseDNS`) give no `source_ip`, so IP-based rules cannot see them.
- Usernames longer than 256 characters are cut.
- Wrong assumed year or timezone gives wrong times without any error.

## 10. Evidence (see CHANGELOG, M2 entry)
Unit, security, timing, fuzz and database tests; mutation checks that deliberately break each protection; throughput measured on a synthetic 7.8 MB file.
