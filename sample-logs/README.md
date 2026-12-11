# Sample logs (synthetic)

These files are **synthetic**. They were written by hand for testing and demonstration; they contain no real
people, systems or traffic. All addresses come from ranges reserved for documentation
(`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`), so they can never point at a real host.

When you upload one, use: **log type** = Linux authentication log (`auth_log`), **timezone** = `UTC`,
**year** = `2026`.

| File | What it shows | What a detection should (eventually) say |
|---|---|---|
| `clean.log` | Normal logins, sudo, cron sessions | No alerts |
| `bruteforce.log` | 12 failed root logins plus invalid-user probes from one address within a minute | Repeated failed logins |
| `spray.log` | 8 different usernames tried from one address | Many usernames from one address |
| `success_after_failures.log` | 6 failures, then a successful login for the same user and address | Success after repeated failures |

To test with your own logs, use only logs from systems you own or are explicitly authorised to analyse.
Do not commit real logs to the repository.
