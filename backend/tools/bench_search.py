"""Measure event-search latency and show the query plans (NFR-PERF-02).

Usage (against a database that already holds a large events table):
  SLA_DB_HOST=localhost SLA_DB_USER=... SLA_DB_PASSWORD=... SLA_DB_NAME=sla_bench \
  DJANGO_SETTINGS_MODULE=config.settings.dev python tools/bench_search.py
Uses the real search code and the real 30 s statement timeout. Timings are wall-clock medians of
three runs on whatever machine runs this: they are measurements, not guarantees.
"""

import re
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import django  # noqa: E402

django.setup()

from django.db import OperationalError, connection  # noqa: E402
from django.http import QueryDict  # noqa: E402

from logs.event_search import parse_filters, search_events  # noqa: E402

DAY = "from=2026-11-23T00:00:00Z"
CASES = [
    ("no filters, newest first", ""),
    ("last day", DAY),
    ("source_ip exact, very common", "source_ip=10.0.0.0"),
    ("source_ip exact, rare", "source_ip=10.0.15.130"),
    ("source_ip CIDR /24", "source_ip=10.0.0.0/24"),
    ("source_ip CIDR /16 (almost everything)", "source_ip=10.0.0.0/16"),
    ("username + last day", f"username=user0&{DAY}"),
    ("severity=low (about 40%)", "severity=low"),
    ("severity=critical (no rows)", "severity=critical"),
    ("event_type + hostname", "event_type=auth.failed_password&hostname=web01"),
    ("keyword 'Failed password' (common)", "q=Failed password"),
    ("keyword '10.0.0.0' (about 5%)", "q=10.0.0.0"),
    ("keyword 'user299' (rare)", "q=user299"),
    ("keyword 'zzq' (no match)", "q=zzq"),
    ("keyword + last day", f"q=Failed password&{DAY}"),
    ("sort by severity, no filter", "ordering=severity"),
    ("sort by -source_ip, no filter", "ordering=-source_ip"),
    ("sort by username, no filter", "ordering=username"),
    ("sort by -severity + last day", f"ordering=-severity&{DAY}"),
    ("upload filter (all rows)", "upload=1"),
]


SCAN = re.compile(
    r"(Seq Scan on \w+"
    r"|Index (?:Only )?Scan(?: Backward)? using \w+ on \w+"
    r"|Bitmap Index Scan on \w+)"
)


def plan_summary(queryset) -> str:
    text = queryset[:50].explain(analyze=True)
    scans = []
    for found in SCAN.findall(text):
        label = (
            found.replace(" Backward", " (backward)").replace(" using ", " ").replace(" on ", " ")
        )
        if "logs_logsource" not in label and label not in scans:
            scans.append(label)
    sort = re.search(r"Sort Method: (.+?)  ", text)
    return "; ".join(scans) + (f"; sort: {sort.group(1)}" if sort else "")


def timed(callable_):
    started = time.perf_counter()
    result = callable_()
    return (time.perf_counter() - started) * 1000, result


def measure(query):
    queryset = search_events(parse_filters(QueryDict(query)))
    count_ms, count = timed(queryset.count)
    page_times = []
    for _ in range(3):
        ms, _page = timed(lambda: list(search_events(parse_filters(QueryDict(query)))[:50]))
        page_times.append(ms)
    return count, count_ms, statistics.median(page_times), plan_summary(queryset)


rows = []
for name, query in CASES:
    try:
        rows.append((name, *measure(query)))
    except OperationalError as exc:
        connection.close()
        rows.append((name, -1, 0, 0, f"CANCELLED: {str(exc).splitlines()[0]}"))

width = max(len(r[0]) for r in rows)
print(f"{'case':<{width}}  {'rows':>8}  {'count ms':>8}  {'page ms':>8}  plan of the page query")
for name, count, count_ms, page_ms, plan in rows:
    print(f"{name:<{width}}  {count:>8}  {count_ms:>8.0f}  {page_ms:>8.0f}  {plan}")

deep_ms, _ = timed(lambda: list(search_events(parse_filters(QueryDict("")))[999_950:1_000_000]))
print(f"\ndeep page (rows 999,951 to 1,000,000, newest first): {deep_ms:.0f} ms")
window_ms, _ = timed(lambda: list(search_events(parse_filters(QueryDict("")))[9_950:10_000]))
print(f"last page inside the 10,000-result window (rows 9,951 to 10,000): {window_ms:.0f} ms")
