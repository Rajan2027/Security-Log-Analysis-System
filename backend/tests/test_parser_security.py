"""Hostile-input behaviour of the parser, line reader and sanitiser (no database)."""

import io
import random
import time

import pytest

from logs.dedup import OccurrenceCounter, dedup_hash
from logs.parsing import ParseContext, ParsedEvent, ParseFailureInfo, get_parser
from logs.parsing.lines import MAX_LINE_BYTES, iter_log_lines
from logs.parsing.sanitize import neutralize

PARSER = get_parser("auth_log")


def parse(line, tz="UTC", year=2026):
    return PARSER.parse(neutralize(line), ParseContext(tz, year))


class TestForgedFields:
    """AC-ING-08: attacker-chosen text must never change which address a line is attributed to."""

    def test_username_imitating_another_endpoint(self):
        e = parse(
            "Dec  4 10:00:00 web01 sshd[7]: Failed password for invalid user x from 10.0.0.1 port 1 ssh2 from 203.0.113.9 port 5555 ssh2"
        )
        assert e.source_ip == "203.0.113.9"
        assert e.username == "x from 10.0.0.1 port 1 ssh2"

    def test_invalid_user_imitating_another_endpoint(self):
        e = parse(
            "Dec  4 10:00:02 web01 sshd[7]: Invalid user root from 6.6.6.6 port 1 from 203.0.113.9 port 5557"
        )
        assert e.source_ip == "203.0.113.9"
        assert e.username == "root from 6.6.6.6 port 1"

    def test_accepted_line_with_forged_key_fingerprint_text(self):
        e = parse(
            "Dec  4 10:00:00 web01 sshd[7]: Accepted publickey for evil from 1.1.1.1 port 1 ssh2: RSA SHA256:aaa from 203.0.113.9 port 2 ssh2: RSA SHA256:bbb"
        )
        assert e.source_ip == "203.0.113.9"
        assert e.username.startswith("evil from 1.1.1.1")

    def test_sudo_command_cannot_overwrite_the_target_user(self):
        e = parse(
            "Dec  4 10:00:04 web01 sudo:    mallory : TTY=pts/1 ; PWD=/tmp ; USER=root ; COMMAND=/bin/echo ; USER=nobody ; COMMAND=/bin/false"
        )
        assert e.attributes["target_user"] == "root"
        assert e.attributes["command"] == "/bin/echo ; USER=nobody ; COMMAND=/bin/false"

    def test_markup_and_sql_text_are_kept_verbatim_as_data(self):
        # Output encoding / parameterised queries are the defences; the parser must not "clean" data.
        e = parse(
            "Dec  4 10:00:01 web01 sshd[7]: Failed password for invalid user <script>alert(1)</script> from 203.0.113.9 port 5556 ssh2"
        )
        assert e.username == "<script>alert(1)</script>"
        e = parse(
            "Dec  4 10:00:03 web01 sshd[7]: Failed password for invalid user ' OR 1=1 -- from 203.0.113.9 port 5558 ssh2"
        )
        assert e.username == "' OR 1=1 --"


class TestNeutralize:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("a\x1b[31mred", "a\\x1b[31mred"),
            ("nul\x00byte", "nul\\x00byte"),
            ("del\x7fchar", "del\\x7fchar"),
            ("c1\x85nel", "c1\\x85nel"),
            ("bidi\u202eevil", "bidi\\u202eevil"),
            ("line\u2028sep", "line\\u2028sep"),
            ("zero\u200bwidth", "zero\\u200bwidth"),
            ("carriage\rreturn", "carriage\\x0dreturn"),
        ],
    )
    def test_unsafe_characters_become_visible_escapes(self, raw, expected):
        assert neutralize(raw) == expected

    def test_ordinary_text_including_unicode_and_tabs_is_unchanged(self):
        text = "caf\u00e9 \u65e5\u672c\u8a9e \u00bf\t ok"
        assert neutralize(text) == text

    def test_output_never_contains_control_characters(self):
        rng = random.Random(7)
        junk = "".join(chr(rng.randrange(0, 0x3000)) for _ in range(5000))
        assert all(ord(c) >= 0x20 or c == "\t" for c in neutralize(junk))
        assert not any(0x7F <= ord(c) <= 0x9F for c in neutralize(junk))


class TestLineReader:
    def test_splits_only_on_line_feed(self):
        data = b"first\xc2\x85part\nsecond\xe2\x80\xa8part\n"
        lines = [t for _, t, _ in iter_log_lines(io.BytesIO(data))]
        assert lines == ["first\x85part", "second\u2028part"]

    def test_crlf_missing_final_newline_and_empty_input(self):
        assert [t for _, t, _ in iter_log_lines(io.BytesIO(b"a\r\nb"))] == ["a", "b"]
        assert list(iter_log_lines(io.BytesIO(b""))) == []

    def test_invalid_utf8_becomes_visible_escapes(self):
        ((_, text, _),) = list(iter_log_lines(io.BytesIO(b"bad \xff\xfe byte\n")))
        assert text == "bad \\xff\\xfe byte"

    def test_overlong_line_is_cut_flagged_and_does_not_swallow_the_next_line(self):
        data = b"A" * 20000 + b"\nnext\n"
        out = list(iter_log_lines(io.BytesIO(data)))
        assert out[0][0] == 1 and len(out[0][1]) == MAX_LINE_BYTES and out[0][2] is True
        assert out[1] == (2, "next", False)

    def test_line_exactly_at_the_limit_is_not_truncated(self):
        ((_, text, truncated),) = list(iter_log_lines(io.BytesIO(b"B" * MAX_LINE_BYTES + b"\n")))
        assert len(text) == MAX_LINE_BYTES and truncated is False
        ((_, text, truncated),) = list(
            iter_log_lines(io.BytesIO(b"B" * (MAX_LINE_BYTES + 1) + b"\n"))
        )
        assert len(text) == MAX_LINE_BYTES and truncated is True


class TestDedupKey:
    LINE = "Dec  4 03:00:07 web01 sshd[3000]: Failed password for root from 203.0.113.99 port 40000 ssh2"

    def test_golden_values_never_change(self):
        # If this fails the hash changed: re-uploads would stop being recognised as duplicates.
        assert (
            dedup_hash(1, self.LINE, 0)
            == "a09f44d01d3b128f52581c61042ca04f9be442029b4afa4350abb5dc1b2920fb"
        )
        assert (
            dedup_hash(1, self.LINE, 1)
            == "39296af1575a87b759af0edc3757ede468f78eae1f772dda1e2e9249116a8c8c"
        )

    def test_inputs_all_matter(self):
        base = dedup_hash(1, self.LINE, 0)
        assert dedup_hash(2, self.LINE, 0) != base
        assert dedup_hash(1, self.LINE + " ", 0) != base
        assert dedup_hash(1, self.LINE, 1) != base

    def test_occurrence_counter_counts_identical_lines_independently(self):
        counter = OccurrenceCounter()
        assert [
            counter.next_index("a"),
            counter.next_index("a"),
            counter.next_index("b"),
            counter.next_index("a"),
        ] == [0, 1, 0, 2]


class TestAdversarialTiming:
    """T-05: hostile lines must not burn CPU. The budget is generous for a 1-CPU machine."""

    BUDGET_SECONDS = 0.25
    HEAD = "Dec  4 05:12:01 web01 sshd[1]: "

    @pytest.mark.parametrize(
        "line",
        [
            "Dec  4 05:12:01 web01 sshd[1]: Failed password for " + "a " * 4000,
            "Dec  4 05:12:01 web01 sshd[1]: Failed password for invalid user " + " from " * 1300,
            "Dec  4 05:12:01 web01 sshd[1]: Failed password for root" + " from x port 1" * 560,
            "Dec  4 05:12:01 web01 sshd[1]: Accepted " + "password for " * 600,
            "Dec  4 05:12:01 web01 sshd[1]: Accepted publickey for u from 1.2.3.4 port 1 ssh2: "
            + ": " * 3500,
            "Dec  4 05:12:01 web01 sudo:    alice : TTY=pts/0 ; PWD=/x" + " ; USER=x" * 900,
            "Dec  4 05:12:01 web01 sudo:    alice : " + "TTY=a ; PWD=" * 650,
            "Dec  4 05:12:01 web01 sshd[1]: pam_unix(sshd:session): session opened for user "
            + "a(uid=1)" * 900,
            "Dec  4 05:12:01 web01 sshd[1]: pam_unix(sshd:auth): authentication failure;"
            + " user=" * 1300,
            "Dec  4 05:12:01 web01 sshd[1]: Connection closed by " + " port " * 1300,
            "Dec  4 05:12:01 web01 sshd[1]: Disconnected from " + "a " * 4000,
            "Dec  4 05:12:01 web01 " + "x" * 8000,
            "Dec  4 05:12:01 web01 " + " " * 8000 + "x",
            "Dec  4 05:12:01 " + "h" * 8000,
            "2026-12-04T05:12:01" + "." + "9" * 8000,
            "x" * 8192,
            "[" * 4000 + "]" * 4000,
        ],
    )
    def test_each_line_parses_quickly(self, line):
        line = neutralize(line)[:MAX_LINE_BYTES]
        started = time.perf_counter()
        outcome = PARSER.parse(line, ParseContext("UTC", 2026))
        elapsed = time.perf_counter() - started
        assert isinstance(outcome, ParsedEvent | ParseFailureInfo)
        assert elapsed < self.BUDGET_SECONDS, f"{elapsed:.3f}s"

    def test_random_input_never_raises(self):
        rng = random.Random(20261204)
        starts = [
            "",
            "Dec  4 05:12:01 web01 ",
            "Dec  4 05:12:01 web01 sshd[1]: ",
            "2026-12-04T05:12:01Z h sshd[1]: ",
        ]
        words = [
            "Failed",
            "password",
            "for",
            "invalid",
            "user",
            "from",
            "port",
            "ssh2",
            "Accepted",
            "pam_unix(",
            ":session):",
            "sudo",
            " : ",
            "TTY=",
            "USER=",
            "COMMAND=",
            "uid=",
            "(",
            ")",
            "[",
            "]",
            "1.2.3.4",
            "::1",
            "\x00",
            "\x1b",
            "\u202e",
            "é",
        ]
        for _ in range(3000):
            body = "".join(
                rng.choice(words) + rng.choice(["", " ", "  "]) for _ in range(rng.randrange(0, 40))
            )
            raw = rng.choice(starts) + body
            outcome = PARSER.parse(neutralize(raw), ParseContext("UTC", 2026))
            assert isinstance(outcome, ParsedEvent | ParseFailureInfo)
