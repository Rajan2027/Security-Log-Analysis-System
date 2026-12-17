"""Event search API: filters, sorting, paging, keyword search, details (FR-SRCH, AC-SRCH)."""

import ipaddress
import random
from datetime import UTC, datetime, timedelta

import pytest
from django.db import OperationalError, connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from accounts.models import Role
from logs import views
from logs.models import Event
from logs.parsing.authlog import EVENT_TYPES

from .factories import SEED_BASE, SEED_HOSTS, SEED_IPS, SEED_TYPES, SEED_USERS, seed_events

pytestmark = pytest.mark.django_db
URL = "/api/v1/events/"
postgres_only = pytest.mark.skipif(connection.vendor != "postgresql", reason="needs PostgreSQL")
RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


@pytest.fixture
def client(signed_in):
    return signed_in(Role.ANALYST)[0]


@pytest.fixture
def events(db):
    return seed_events()


def z(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch_all(client, params=None, page_size=100):
    """Follow every page and return (ids, count)."""
    ids, page, count = [], 1, None
    while True:
        response = client.get(URL, {**(params or {}), "page": page, "page_size": page_size})
        assert response.status_code == 200, response.json()
        body = response.json()
        count = body["count"]
        ids += [row["id"] for row in body["results"]]
        if len(ids) >= count or not body["results"]:
            return ids, count
        page += 1


class TestFilterCorrectness:
    def test_random_filter_combinations_match_an_independent_implementation(self, client, events):
        """AC-SRCH-01: 80 random combinations; the API must return exactly the matching set."""
        rng = random.Random(2026)
        for _ in range(80):
            params, checks = {}, []
            if rng.random() < 0.5:
                start = SEED_BASE + timedelta(minutes=rng.randrange(0, 280))
                end = start + timedelta(minutes=rng.randrange(0, 200))
                params["from"], params["to"] = z(start), z(end)
                checks.append(lambda e, s=start, t=end: s <= e.event_time <= t)
            if rng.random() < 0.5:
                chosen = rng.sample(
                    ["info", "low", "medium", "high", "critical"], rng.randrange(1, 4)
                )
                params["severity"] = chosen
                checks.append(lambda e, c=chosen: e.severity in c)
            if rng.random() < 0.4:
                ip = rng.choice([i for i in SEED_IPS if i])
                params["source_ip"] = ip
                checks.append(lambda e, ip=ip: e.source_ip == ip)
            if rng.random() < 0.3:
                user = rng.choice([u for u in SEED_USERS if u])
                params["username"] = user
                checks.append(lambda e, u=user: e.username == u)
            if rng.random() < 0.3:
                host = rng.choice(SEED_HOSTS)
                params["hostname"] = host
                checks.append(lambda e, h=host: e.hostname == h)
            if rng.random() < 0.4:
                types = [t[0] for t in rng.sample(SEED_TYPES, rng.randrange(1, 3))]
                params["event_type"] = types
                checks.append(lambda e, t=types: e.event_type in t)
            if rng.random() < 0.3:
                upload = rng.choice(events).upload_id
                params["upload"] = upload
                checks.append(lambda e, u=upload: e.upload_id == u)
            if rng.random() < 0.3:
                source = rng.choice(events).source_id
                params["source"] = source
                checks.append(lambda e, s=source: e.source_id == s)
            if rng.random() < 0.4:
                word = rng.choice(["password", "ROOT", "ssh", "open", "accepted", "100%_"])
                params["q"] = word
                checks.append(lambda e, w=word: w.lower() in e.message.lower())
            expected = {e.id for e in events if all(check(e) for check in checks)}
            ids, count = fetch_all(client, params)
            assert (set(ids), count) == (expected, len(expected)), params
            assert len(ids) == len(set(ids))

    def test_the_time_range_includes_both_ends(self, client, events):
        edge = events[0].event_time
        ids, _ = fetch_all(client, {"from": z(edge), "to": z(edge)})
        assert set(ids) == {e.id for e in events if e.event_time == edge}

    def test_time_zone_offsets_are_converted_not_ignored(self, client, events):
        start = SEED_BASE + timedelta(hours=2)
        offset = start.astimezone(timezone_plus_5_30())
        ids_offset, _ = fetch_all(client, {"from": offset.isoformat()})
        ids_utc, _ = fetch_all(client, {"from": z(start)})
        assert set(ids_offset) == set(ids_utc)

    def test_a_date_without_an_offset_is_treated_as_utc(self, client, events):
        start = SEED_BASE + timedelta(hours=2)
        naive, _ = fetch_all(client, {"from": start.strftime("%Y-%m-%dT%H:%M:%S")})
        explicit, _ = fetch_all(client, {"from": z(start)})
        assert set(naive) == set(explicit)

    def test_combined_filters_narrow_the_results(self, client, events):
        everything = fetch_all(client)[1]
        by_ip = fetch_all(client, {"source_ip": "203.0.113.5"})[1]
        both = fetch_all(client, {"source_ip": "203.0.113.5", "severity": "low"})[1]
        assert everything > by_ip > both >= 0


def timezone_plus_5_30():
    from datetime import timezone

    return timezone(timedelta(hours=5, minutes=30))


class TestNetworkSearch:
    @postgres_only
    @pytest.mark.parametrize(
        "text",
        [
            "203.0.113.0/24",
            "203.0.113.5/32",
            "203.0.113.77/24",
            "2001:db8::/32",
            "198.51.100.0/25",
            "0.0.0.0/0",
        ],
    )
    def test_cidr_matches_exactly_the_addresses_inside(self, client, events, text):
        network = ipaddress.ip_network(text, strict=False)
        expected = {
            e.id
            for e in events
            if e.source_ip
            and ipaddress.ip_address(e.source_ip).version == network.version
            and ipaddress.ip_address(e.source_ip) in network
        }
        ids, _ = fetch_all(client, {"source_ip": text})
        assert set(ids) == expected and expected

    @pytest.mark.skipif(connection.vendor == "postgresql", reason="PostgreSQL supports CIDR")
    def test_cidr_is_refused_clearly_without_postgresql(self, client, events):
        response = client.get(URL, {"source_ip": "203.0.113.0/24"})
        assert (response.status_code, response.json()["error"]["code"]) == (
            400,
            "cidr_not_supported",
        )

    def test_ipv6_exact_match_uses_the_normal_form(self, client, events):
        ids, _ = fetch_all(client, {"source_ip": "2001:0db8:0000:0000:0000:0000:0000:0005"})
        assert set(ids) == {e.id for e in events if e.source_ip == "2001:db8::5"}


class TestSortingAndPaging:
    @pytest.mark.parametrize(
        "ordering",
        [
            "event_time",
            "-event_time",
            "source_ip",
            "-source_ip",
            "username",
            "-username",
            "hostname",
            "-hostname",
            "event_type",
            "-event_type",
            "severity",
            "-severity",
        ],
    )
    def test_pages_partition_the_results_in_a_stable_order(self, client, events, ordering):
        """AC-SRCH-02: no row is skipped or repeated, and ties are broken by id."""
        ids, count = fetch_all(client, {"ordering": ordering}, page_size=7)
        assert count == len(events) == len(ids) == len(set(ids))
        by_id = {e.id: e for e in events}
        field, descending = ordering.lstrip("-"), ordering.startswith("-")
        if field == "severity":
            key = lambda e: RANK[e.severity]  # noqa: E731
        elif field == "source_ip" and connection.vendor == "postgresql":
            # PostgreSQL sorts the inet type numerically, IPv4 before IPv6.
            def key(e):
                if e.source_ip is None:
                    return None
                address = ipaddress.ip_address(e.source_ip)
                return (address.version, int(address))
        elif connection.vendor == "postgresql" and field in {"username", "hostname", "event_type"}:
            # Text order follows the database's locale (glibc ignores punctuation, so "' OR 1=1"
            # sorts among the letters), not Python's code-point order. Take the expected order
            # from the database itself: this test checks paging, not which locale PostgreSQL uses.
            ranks = {
                value: position
                for position, value in enumerate(
                    Event.objects.order_by(field).values_list(field, flat=True).distinct()
                )
            }
            key = lambda e: ranks[getattr(e, field)]  # noqa: E731
        else:
            key = lambda e: getattr(e, field)  # noqa: E731
        previous = None
        for event_id in ids:
            event = by_id[event_id]
            current = key(event)
            if previous is not None and current is not None and key(previous) is not None:
                ordered = key(previous) >= current if descending else key(previous) <= current
                assert ordered, (ordering, previous.id, event.id)
                if key(previous) == current:  # tie: the primary key decides
                    assert (previous.id > event.id) if descending else (previous.id < event.id)
            previous = event

    def test_default_order_is_newest_first(self, client, events):
        ids, _ = fetch_all(client)
        times = [next(e.event_time for e in events if e.id == i) for i in ids]
        assert times == sorted(times, reverse=True)

    def test_page_size_is_capped_and_an_out_of_range_page_is_a_404(self, client, events):
        assert client.get(URL, {"page_size": 100000}).json()["page_size"] == 100
        response = client.get(
            URL, {"page": 50}
        )  # 300 events: far past the last page, inside the window
        assert (response.status_code, response.json()["error"]["code"]) == (404, "not_found")

    def test_paging_stops_at_the_result_window_and_says_why(self, client, events):
        inside = client.get(URL, {"page": 200, "page_size": 50})  # rows 9,951 to 10,000: allowed
        assert inside.status_code == 404  # only 300 events exist, so the page is empty, not refused
        beyond = client.get(URL, {"page": 201, "page_size": 50})  # would reach row 10,050
        error = beyond.json()["error"]
        assert (beyond.status_code, error["code"]) == (400, "result_window_too_large")
        assert "Narrow" in error["message"]
        assert client.get(URL, {"page_size": 100}).json()["window_limit"] == 10_000

    def test_an_empty_result_is_an_empty_page_not_an_error(self, client, events):
        body = client.get(URL, {"username": "nobody-with-this-name"}).json()
        assert (body["count"], body["results"]) == (0, [])


class TestKeywordSearch:
    def test_case_insensitive_substring(self, client, events):
        expected = {e.id for e in events if "passw" in e.message.lower()}
        assert set(fetch_all(client, {"q": "PASSW"})[0]) == expected and expected

    def test_percent_and_underscore_are_literal_characters(self, client, events):
        literal = {e.id for e in events if "100%_" in e.message}
        assert set(fetch_all(client, {"q": "100%_"})[0]) == literal and literal
        assert fetch_all(client, {"q": "%%%"})[1] == len([e for e in events if "%%%" in e.message])

    def test_search_covers_the_message_not_the_raw_line(self, client, events):
        assert fetch_all(client, {"q": "raw line"})[1] == 0

    @pytest.mark.parametrize("q", ["ab", "x" * 201])
    def test_length_limits(self, client, q):
        response = client.get(URL, {"q": q})
        assert response.status_code == 400 and "q" in response.json()["error"]["fields"]


HOSTILE = [
    "' OR '1'='1",
    "'; DROP TABLE logs_event; --",
    '" OR ""="',
    "1; SELECT pg_sleep(5)",
    "%' OR 1=1 --",
    "\\",
    "💥",
    "..\\..\\x",
    "' UNION SELECT NULL--",
]


class TestHostileInput:
    @pytest.mark.parametrize("probe", HOSTILE)
    @pytest.mark.parametrize("field", ["username", "hostname", "q"])
    def test_text_filters_treat_input_as_data(self, client, events, field, probe):
        before = Event.objects.count()
        padded = probe if field != "q" else f"{probe} xyz"
        response = client.get(URL, {field: padded})
        assert response.status_code == 200 and response.json()["count"] == 0
        assert Event.objects.count() == before

    def test_an_injection_looking_user_name_matches_only_exactly(self, client, events):
        ids, _ = fetch_all(client, {"username": "' OR 1=1 --"})
        assert set(ids) == {e.id for e in events if e.username == "' OR 1=1 --"} and ids

    @pytest.mark.parametrize(
        "params",
        [
            {"severity": "high' OR '1'='1"},
            {"event_type": "x'; DROP TABLE logs_event;--"},
            {"ordering": "event_time; DROP TABLE logs_event"},
            {"ordering": "password"},
            {"source_ip": "1.2.3.4' OR '1'='1"},
            {"source": "1 OR 1=1"},
            {"upload": "-1"},
            {"from": "2026-01-01' OR 1=1"},
        ],
    )
    def test_structured_filters_reject_hostile_values_before_the_database(
        self, client, events, params
    ):
        response = client.get(URL, params)
        assert response.status_code == 400 and Event.objects.count() == len(events)


class TestValidation:
    @pytest.mark.parametrize(
        "params,field",
        [
            ({"severity": "catastrophic"}, "severity"),
            ({"event_type": "nonsense"}, "event_type"),
            ({"source_ip": "999.1.1.1"}, "source_ip"),
            ({"source_ip": "1.2.3"}, "source_ip"),
            ({"source_ip": "1.2.3.4/33"}, "source_ip"),
            ({"from": "yesterday"}, "from_"),
            ({"from": "2026-12-05T00:00:00Z", "to": "2026-12-04T00:00:00Z"}, "to"),
            ({"ordering": "message"}, "ordering"),
            ({"username": ""}, "username"),
            ({"source": "0"}, "source"),
        ],
    )
    def test_bad_values_name_the_field(self, client, params, field):
        response = client.get(URL, params)
        body = response.json()["error"]
        assert (response.status_code, body["code"]) == (400, "validation_error")
        assert field in body["fields"]

    def test_a_misspelt_parameter_is_an_error_not_a_silently_unfiltered_list(self, client, events):
        response = client.get(URL, {"severty": "high"})
        body = response.json()["error"]
        assert (response.status_code, body["code"]) == (400, "unknown_parameter")
        assert "severty" in body["message"]


class TestResponseShape:
    def test_list_items_are_lean_and_label_truncated_messages(self, client, events):
        long_event = Event.objects.create(
            upload=events[0].upload, source=events[0].source, line_no=9999, event_time=SEED_BASE,
            category="other", event_type="log.unclassified", severity="info", message="m" * 400,
            raw_line="r", dedup_hash="z" * 64,
        )  # fmt: skip
        row = next(
            r for r in client.get(URL, {"q": "mmm"}).json()["results"] if r["id"] == long_event.id
        )
        assert len(row["message"]) == 300 and row["message_truncated"] is True
        assert "raw_line" not in row and "attributes" not in row
        assert {
            "id",
            "event_time",
            "source_ip",
            "username",
            "hostname",
            "event_type",
            "severity",
            "source_name",
        } <= set(row)

    def test_no_query_per_row(self, client, events):
        """Exactly two queries touch the application's tables (a COUNT and one page with the log
        source joined in), however many rows are returned: no N+1."""
        with CaptureQueriesContext(connection) as queries:
            body = client.get(URL, {"page_size": 100}).json()
        assert len(body["results"]) == 100
        on_logs = [q["sql"] for q in queries.captured_queries if "logs_" in q["sql"]]
        assert len(on_logs) == 2, on_logs
        assert sum("COUNT(" in sql for sql in on_logs) == 1
        assert not any("raw_line" in sql for sql in on_logs)  # heavy columns stay in the database


class TestDetailAndFacets:
    def test_detail_has_everything_needed_to_investigate(self, client, events):
        event = events[3]
        body = client.get(f"{URL}{event.id}/").json()
        assert body["raw_line"] == "raw line 3" and body["attributes"] == {}
        assert body["upload"] == {
            "id": event.upload_id,
            "original_filename": event.upload.original_filename,
        }
        assert body["source_name"] == event.source.name and body["event_type"] == event.event_type

    def test_unknown_event_is_a_404(self, client):
        assert client.get(f"{URL}99999999/").status_code == 404

    def test_facets_list_every_parser_event_type_and_all_sources(self, client, events):
        body = client.get(f"{URL}facets/").json()
        assert {t["value"] for t in body["event_types"]} == set(EVENT_TYPES)
        assert [s["name"] for s in body["sources"]] == ["seed-a", "seed-b"]
        assert [s["value"] for s in body["severities"]] == [
            "info",
            "low",
            "medium",
            "high",
            "critical",
        ]

    def test_viewers_may_search_and_anonymous_users_may_not(self, signed_in, events):
        viewer, _ = signed_in(Role.VIEWER)
        assert viewer.get(URL).status_code == 200
        assert viewer.get(f"{URL}{events[0].id}/").status_code == 200
        assert APIClient().get(URL).status_code == 401
        assert APIClient().get(f"{URL}{events[0].id}/").status_code == 401


class TestRunawayQueries:
    @postgres_only
    def test_the_database_connection_has_a_statement_timeout(self):
        with connection.cursor() as cursor:
            cursor.execute("SHOW statement_timeout")
            assert cursor.fetchone()[0] == "30s"

    def test_a_cancelled_query_becomes_a_clear_503(self, client, monkeypatch):
        def boom(filters):
            raise OperationalError("canceling statement due to statement timeout")

        monkeypatch.setattr(views, "search_events", boom)
        response = client.get(URL)
        assert (response.status_code, response.json()["error"]["code"]) == (503, "query_timeout")

    def test_other_database_errors_are_not_disguised(self, client, monkeypatch):
        def boom(filters):
            raise OperationalError("something else broke")

        monkeypatch.setattr(views, "search_events", boom)
        with pytest.raises(OperationalError):
            client.get(URL)
