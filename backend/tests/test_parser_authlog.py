"""Pure parser behaviour (no database)."""

from datetime import UTC, datetime

import pytest

from logs.parsing import ParseContext, ParsedEvent, ParseFailureInfo, get_parser

PARSER = get_parser("auth_log")


def parse(line, tz="UTC", year=2026):
    return PARSER.parse(line, ParseContext(tz, year))


def at(*args):
    return datetime(*args, tzinfo=UTC)


class TestSshdEvents:
    def test_failed_password(self):
        e = parse(
            "Dec  4 05:12:01 web01 sshd[1234]: Failed password for root from 203.0.113.5 port 52114 ssh2"
        )
        assert isinstance(e, ParsedEvent)
        assert e.event_time == at(2026, 12, 4, 5, 12, 1)
        assert (e.hostname, e.process, e.pid) == ("web01", "sshd", 1234)
        assert (e.username, e.source_ip, e.protocol) == ("root", "203.0.113.5", "ssh")
        assert (e.event_type, e.category, e.severity) == (
            "auth.failed_password",
            "authentication",
            "low",
        )
        assert e.attributes == {"source_port": 52114}

    def test_failed_password_for_invalid_user(self):
        e = parse(
            "Dec  4 05:12:02 web01 sshd[1]: Failed password for invalid user admin from 203.0.113.5 port 52115 ssh2"
        )
        assert (e.username, e.event_type) == ("admin", "auth.failed_password")
        assert e.attributes["invalid_user"] is True

    def test_accepted_publickey_with_fingerprint(self):
        e = parse(
            "Dec  4 05:12:03 web01 sshd[1]: Accepted publickey for alice from 198.51.100.10 port 50122 ssh2: ED25519 SHA256:abc"
        )
        assert (e.event_type, e.severity, e.username) == ("auth.login_success", "info", "alice")
        assert e.source_ip == "198.51.100.10"
        assert e.attributes["auth_method"] == "publickey"

    def test_accepted_password(self):
        e = parse(
            "Dec  4 05:12:03 web01 sshd[1]: Accepted password for bob from 198.51.100.22 port 41888 ssh2"
        )
        assert (e.username, e.attributes["auth_method"]) == ("bob", "password")

    def test_failed_publickey(self):
        e = parse(
            "Dec  4 05:12:03 web01 sshd[1]: Failed publickey for carol from 198.51.100.31 port 40101 ssh2: RSA SHA256:abcd"
        )
        assert (e.event_type, e.username, e.source_ip) == (
            "auth.failed_publickey",
            "carol",
            "198.51.100.31",
        )

    @pytest.mark.parametrize("tail", [" port 4000", ""])
    def test_invalid_user_with_and_without_port(self, tail):
        e = parse(f"Dec  4 05:12:04 web01 sshd[1]: Invalid user oracle from 203.0.113.9{tail}")
        assert (e.event_type, e.username, e.source_ip) == (
            "auth.invalid_user",
            "oracle",
            "203.0.113.9",
        )

    def test_ipv6_source(self):
        e = parse(
            "Dec  4 05:12:05 web01 sshd[1]: Failed password for root from 2001:db8::5 port 4000 ssh2"
        )
        assert e.source_ip == "2001:db8::5"

    def test_hostname_instead_of_address_is_kept_as_attribute(self):
        e = parse(
            "Dec  4 05:12:05 web01 sshd[1]: Failed password for root from evil.example.org port 22 ssh2"
        )
        assert e.source_ip is None
        assert e.attributes["source_host"] == "evil.example.org"

    def test_sshd_session_process_name(self):
        e = parse(
            "Dec  4 05:12:05 web01 sshd-session[9]: Failed password for root from 203.0.113.5 port 22 ssh2"
        )
        assert (e.process, e.event_type) == ("sshd-session", "auth.failed_password")

    @pytest.mark.parametrize(
        "msg,who,preauth",
        [
            (
                "Connection closed by authenticating user root 203.0.113.50 port 5001 [preauth]",
                "root",
                True,
            ),
            ("Connection closed by 203.0.113.50 port 5001 [preauth]", "", True),
            ("Connection closed by 203.0.113.50 port 5001", "", False),
        ],
    )
    def test_connection_closed(self, msg, who, preauth):
        e = parse(f"Dec  4 05:12:06 web01 sshd[1]: {msg}")
        assert (e.event_type, e.username, e.source_ip) == ("connection.closed", who, "203.0.113.50")
        assert e.attributes.get("preauth", False) is preauth

    def test_disconnected_from_invalid_user(self):
        e = parse(
            "Dec  4 05:12:06 web01 sshd[1]: Disconnected from invalid user admin 203.0.113.44 port 40100 [preauth]"
        )
        assert (e.event_type, e.username, e.attributes["invalid_user"]) == (
            "connection.disconnected",
            "admin",
            True,
        )

    def test_disconnected_from_authenticated_user(self):
        e = parse(
            "Dec  4 05:12:06 web01 sshd[1]: Disconnected from user alice 198.51.100.10 port 50122"
        )
        assert (e.username, e.source_ip) == ("alice", "198.51.100.10")

    def test_received_disconnect(self):
        e = parse(
            "Dec  4 05:12:06 web01 sshd[1]: Received disconnect from 203.0.113.44 port 40100:11: Bye Bye [preauth]"
        )
        assert (e.event_type, e.source_ip) == ("connection.disconnect_received", "203.0.113.44")


class TestOtherSources:
    def test_pam_session_opened_and_closed(self):
        opened = parse(
            "Dec  4 05:00:00 web01 sshd[1]: pam_unix(sshd:session): session opened for user alice(uid=1000) by (uid=0)"
        )
        closed = parse(
            "Dec  4 05:00:01 web01 sshd[1]: pam_unix(sshd:session): session closed for user alice"
        )
        assert (opened.event_type, opened.username) == ("session.opened", "alice")
        assert opened.attributes == {"uid": 1000, "pam_service": "sshd"}
        assert (closed.event_type, closed.username) == ("session.closed", "alice")

    def test_pam_session_for_cron_and_sudo(self):
        e = parse(
            "Dec  4 05:00:00 web01 CRON[2201]: pam_unix(cron:session): session opened for user root(uid=0) by (uid=0)"
        )
        assert (e.process, e.attributes["pam_service"]) == ("CRON", "cron")

    def test_pam_authentication_failure(self):
        e = parse(
            "Dec  4 05:00:00 web01 sshd[12]: pam_unix(sshd:auth): authentication failure; logname= uid=0 euid=0 tty=ssh ruser= rhost=203.0.113.44  user=root"
        )
        assert (e.event_type, e.username, e.source_ip) == (
            "auth.pam_failure",
            "root",
            "203.0.113.44",
        )

    def test_sudo_command(self):
        e = parse(
            "Dec  4 05:00:00 web01 sudo:    alice : TTY=pts/0 ; PWD=/home/alice ; USER=root ; COMMAND=/usr/bin/apt update"
        )
        assert (e.event_type, e.username, e.severity) == ("privilege.sudo_command", "alice", "info")
        assert e.attributes == {
            "tty": "pts/0",
            "cwd": "/home/alice",
            "target_user": "root",
            "command": "/usr/bin/apt update",
        }

    def test_sudo_incorrect_password(self):
        e = parse(
            "Dec  4 05:00:00 web01 sudo:    alice : 3 incorrect password attempts ; TTY=pts/0 ; PWD=/ ; USER=root ; COMMAND=/bin/ls"
        )
        assert (e.event_type, e.attributes["attempts"]) == ("privilege.sudo_auth_failure", 3)

    def test_sudo_not_in_sudoers(self):
        e = parse(
            "Dec  4 05:00:00 web01 sudo:    bob : user NOT in sudoers ; TTY=pts/1 ; PWD=/ ; USER=root ; COMMAND=/bin/cat /etc/shadow"
        )
        assert (e.event_type, e.username) == ("privilege.sudo_denied", "bob")

    def test_repeated_message_notice(self):
        e = parse("Dec  4 05:00:00 web01 last message repeated 3 times")
        assert (e.event_type, e.attributes["repeat_count"], e.process) == (
            "log.repeated_message",
            3,
            "",
        )

    def test_unknown_messages_are_kept_as_unclassified_events_not_failures(self):
        e = parse("Dec  4 05:00:00 web01 systemd-logind[800]: New session 5 of user alice.")
        assert isinstance(e, ParsedEvent)
        assert (e.event_type, e.process, e.category) == (
            "log.unclassified",
            "systemd-logind",
            "other",
        )

    def test_recognised_message_with_unparseable_fields_is_still_an_event(self):
        e = parse("Dec  4 05:00:00 web01 sshd[1]: Failed password for root from")
        assert e.event_type == "auth.failed_password"
        assert e.source_ip is None and e.attributes["fields_not_extracted"] is True


class TestTimestamps:
    LINE = "{} web01 sshd[1]: Failed password for root from 203.0.113.5 port 22 ssh2"

    def test_configured_timezone_is_converted_to_utc(self):
        e = parse(self.LINE.format("Dec  4 05:12:01"), tz="Asia/Kolkata")
        assert e.event_time == at(2026, 12, 3, 23, 42, 1)

    def test_iso_offsets_zulu_and_fraction_digits(self):
        a = parse("2026-12-04T13:30:02.000001+05:30 h sshd[1]: x")
        b = parse("2026-12-04T08:00:03Z h sshd[1]: x")
        c = parse("2026-12-04T08:00:04.123456789+00:00 h sshd[1]: x")
        assert a.event_time == datetime(2026, 12, 4, 8, 0, 2, 1, tzinfo=UTC)
        assert b.event_time == at(2026, 12, 4, 8, 0, 3)
        assert c.event_time == datetime(2026, 12, 4, 8, 0, 4, 123456, tzinfo=UTC)

    def test_iso_without_offset_uses_the_configured_zone(self):
        e = parse("2026-12-04T05:00:00 h sshd[1]: x", tz="Asia/Kolkata")
        assert e.event_time == at(2026, 12, 3, 23, 30, 0)

    def test_year_is_required_for_traditional_timestamps_only(self):
        assert parse(self.LINE.format("Dec  4 05:12:01"), year=None) == ParseFailureInfo(
            "year_required"
        )
        assert isinstance(parse("2026-12-04T05:12:01Z h sshd[1]: x", year=None), ParsedEvent)

    def test_year_rollover_advances_the_year_once(self):
        ctx = ParseContext("UTC", 2026)
        times = [
            PARSER.parse(self.LINE.format(t), ctx).event_time
            for t in ("Dec 30 23:59:50", "Dec 31 12:00:00", "Jan  1 00:00:05", "Jan  2 10:00:00")
        ]
        assert times == [
            at(2026, 12, 30, 23, 59, 50),
            at(2026, 12, 31, 12, 0, 0),
            at(2027, 1, 1, 0, 0, 5),
            at(2027, 1, 2, 10, 0, 0),
        ]
        assert ctx.rollovers == 1

    def test_small_out_of_order_movement_does_not_advance_the_year(self):
        ctx = ParseContext("UTC", 2026)
        for t in ("Dec  4 10:00:00", "Dec  3 23:00:00", "Nov 30 01:00:00", "Dec  5 01:00:00"):
            assert PARSER.parse(self.LINE.format(t), ctx).event_time.year == 2026
        assert ctx.rollovers == 0

    def test_dst_nonexistent_and_ambiguous_local_times_are_flagged(self):
        ctx = ParseContext("America/New_York", 2026)
        skipped = PARSER.parse(self.LINE.format("Mar  8 02:30:00"), ctx)
        normal = PARSER.parse(self.LINE.format("Jun  1 12:00:00"), ctx)
        repeated = PARSER.parse(self.LINE.format("Nov  1 01:30:00"), ctx)
        assert skipped.attributes["timestamp_dst_issue"] == "nonexistent"
        assert "timestamp_dst_issue" not in normal.attributes
        assert repeated.attributes["timestamp_dst_issue"] == "ambiguous"
        assert normal.event_time == at(2026, 6, 1, 16, 0, 0)  # EDT = UTC-4
        assert repeated.event_time == at(2026, 11, 1, 5, 30, 0)  # first occurrence

    def test_unknown_timezone_is_rejected(self):
        with pytest.raises(Exception):  # noqa: B017  (ZoneInfoNotFoundError / ValueError)
            ParseContext("Not/AZone", 2026)


class TestFailures:
    @pytest.mark.parametrize(
        "line,reason",
        [
            ("this is not a syslog line at all", "unrecognized_envelope"),
            ("Dec  4 12:00:00", "unrecognized_envelope"),
            ("Dec  4 12:00:00 web01", "unrecognized_envelope"),
            ("<13>Dec  4 12:00:00 web01 sshd[1]: x", "unrecognized_envelope"),
            ("Foo  4 12:00:00 web01 sshd[1]: x", "invalid_timestamp"),
            ("Feb 30 12:00:00 web01 sshd[1]: x", "invalid_timestamp"),
            ("Dec 32 12:00:00 web01 sshd[1]: x", "invalid_timestamp"),
            ("Dec  4 25:61:61 web01 sshd[1]: x", "invalid_timestamp"),
            ("2026-13-45T10:00:00Z h sshd[1]: x", "invalid_timestamp"),
        ],
    )
    def test_malformed_lines_fail_with_a_reason(self, line, reason):
        assert parse(line) == ParseFailureInfo(reason)
