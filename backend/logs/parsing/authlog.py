"""Parser for Linux authentication logs (/var/log/auth.log, /var/log/secure).

Handles both syslog envelopes seen in practice:
  traditional  "Dec  4 05:12:01 host sshd[123]: message"   (no year, no timezone)
  ISO 8601     "2026-12-04T05:12:01.123456+00:00 host sshd[123]: message"

SECURITY NOTES (see docs/06_SECURITY/THREAT_MODEL.md T-04, T-05, T-18)
- Every field arrives as untrusted text. Attackers choose usernames, so a username can contain
  text that imitates another field ("x from 10.0.0.1 port 1 ssh2"). Real endpoints are therefore
  taken from the END of the message, trying the latest candidate first.
- No pattern here has nested or overlapping unbounded quantifiers; token lengths are bounded and
  lines are capped at 8 KiB upstream. Timing tests exercise adversarial input.
- A recognised message whose fields cannot be extracted still becomes an event (flagged
  `fields_not_extracted`) so an attacker cannot hide failed logins by breaking the format.
"""

import ipaddress
import re
from datetime import UTC, datetime

from .base import MONTHS, ParseContext, ParsedEvent, ParseFailureInfo

TRADITIONAL = re.compile(
    r"^(?P<mon>[A-Z][a-z]{2}) {1,2}(?P<day>\d{1,2}) (?P<hh>\d{2}):(?P<mm>\d{2}):(?P<ss>\d{2}) "
    r"(?P<host>\S{1,255}) (?P<rest>.*)$"
)
ISO = re.compile(
    r"^(?P<base>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?P<frac>\.\d{1,9})?"
    r"(?P<tz>Z|[+-]\d{2}:?\d{2})? (?P<host>\S{1,255}) (?P<rest>.*)$"
)
TAG = re.compile(r"^(?P<proc>[^\s\[\]:]{1,64})(?:\[(?P<pid>\d{1,10})\])?: ?(?P<msg>.*)$")

# Patterns that must match from " from " to the END of the message.
TAIL_PLAIN = re.compile(
    r" from (?P<ip>\S{1,100}) port (?P<port>\d{1,5})(?: (?P<proto>ssh\d?))?\s*$"
)
TAIL_KEY = re.compile(
    r" from (?P<ip>\S{1,100}) port (?P<port>\d{1,5})(?: (?P<proto>ssh\d?))?(?::\s.{0,200})?\s*$"
)
TAIL_INVALID_USER = re.compile(r" from (?P<ip>\S{1,100})(?: port (?P<port>\d{1,5}))?\s*$")
TAIL_SCAN_CHARS = 600

SUDO_FULL = re.compile(
    r"^(?:(?P<head>[^;]{0,200}?) ; )?TTY=(?P<tty>[^;]{0,64}) ; PWD=(?P<pwd>.*?) ; "
    r"USER=(?P<target>[^;\s]{1,64}) ; COMMAND=(?P<cmd>.*)$"
)
UID_SUFFIX = re.compile(r"\(uid=(\d{1,10})\)$")
REPEATED = re.compile(r"^last message repeated (\d{1,9}) times?$")

# event_type -> (category, severity). Event severity is NOT alert severity: alerts come from rules.
EVENT_TYPES = {
    "auth.failed_password": ("authentication", "low"),
    "auth.failed_publickey": ("authentication", "low"),
    "auth.invalid_user": ("authentication", "low"),
    "auth.pam_failure": ("authentication", "low"),
    "auth.login_success": ("authentication", "info"),
    "session.opened": ("session", "info"),
    "session.closed": ("session", "info"),
    "privilege.sudo_command": ("privilege", "info"),
    "privilege.sudo_auth_failure": ("privilege", "low"),
    "privilege.sudo_denied": ("privilege", "low"),
    "connection.closed": ("network", "info"),
    "connection.disconnected": ("network", "info"),
    "connection.disconnect_received": ("network", "info"),
    "log.repeated_message": ("system", "info"),
    "log.unclassified": ("other", "info"),
}
MAX_USERNAME = 256


def _clip(text: str, limit: int) -> str:
    return text[:limit]


def _endpoint(token: str) -> tuple[str | None, str | None]:
    """Return (ip, hostname). sshd logs a name instead of an address when UseDNS is on."""
    candidate = token.split("%", 1)[0].strip("[]")
    try:
        return str(ipaddress.ip_address(candidate)), None
    except ValueError:
        return None, _clip(token, 255)


def _port(text: str | None) -> int | None:
    if text is None:
        return None
    value = int(text)
    return value if 0 <= value <= 65535 else None


def _find_tail(text: str, pattern: re.Pattern) -> re.Match | None:
    """Latest " from " candidate whose remainder matches `pattern` up to the end of the text."""
    floor = max(0, len(text) - TAIL_SCAN_CHARS)
    index = text.rfind(" from ")
    while index >= floor:
        match = pattern.match(text, index)
        if match:
            return match
        index = text.rfind(" from ", 0, index)
    return None


class _Classified:
    __slots__ = ("attrs", "ip", "event_type", "protocol", "username")

    def __init__(self, event_type, *, username="", ip=None, protocol="", attrs=None):
        self.event_type = event_type
        self.username = _clip(username, MAX_USERNAME)
        self.ip = ip
        self.protocol = protocol
        self.attrs = attrs or {}


def _with_endpoint(classified: _Classified, match: re.Match) -> _Classified:
    ip, host = _endpoint(match.group("ip"))
    classified.ip = ip
    if host:
        classified.attrs["source_host"] = host
    port = _port(match.group("port"))
    if port is not None:
        classified.attrs["source_port"] = port
    return classified


def _sshd_user_events(msg, prefix, event_type, tail):
    rest = msg[len(prefix) :]
    invalid = rest.startswith("invalid user ")
    match = _find_tail(rest, tail)
    attrs: dict = {"invalid_user": True} if invalid else {}
    if not match:
        user = rest.removeprefix("invalid user ")
        attrs["fields_not_extracted"] = True
        return _Classified(
            event_type, username=user.partition(" from")[0], protocol="ssh", attrs=attrs
        )
    user = rest[: match.start()].removeprefix("invalid user ").strip()
    classified = _Classified(event_type, username=user, protocol="ssh", attrs=attrs)
    return _with_endpoint(classified, match)


def _classify_sshd(msg: str) -> _Classified | None:
    if msg.startswith("Failed password for "):
        return _sshd_user_events(msg, "Failed password for ", "auth.failed_password", TAIL_PLAIN)
    if msg.startswith("Failed publickey for "):
        return _sshd_user_events(msg, "Failed publickey for ", "auth.failed_publickey", TAIL_KEY)
    if msg.startswith("Accepted "):
        method, _, remainder = msg[len("Accepted ") :].partition(" for ")
        if not remainder:
            return None
        match = _find_tail(remainder, TAIL_KEY)
        attrs = {"auth_method": _clip(method, 40)}
        if not match:
            attrs["fields_not_extracted"] = True
            return _Classified(
                "auth.login_success",
                username=remainder.partition(" from")[0],
                protocol="ssh",
                attrs=attrs,
            )
        classified = _Classified(
            "auth.login_success",
            username=remainder[: match.start()].strip(),
            protocol="ssh",
            attrs=attrs,
        )
        return _with_endpoint(classified, match)
    if msg.startswith("Invalid user "):
        return _sshd_user_events(msg, "Invalid user ", "auth.invalid_user", TAIL_INVALID_USER)
    for prefix, event_type in (
        ("Connection closed by ", "connection.closed"),
        ("Disconnected from ", "connection.disconnected"),
    ):
        if msg.startswith(prefix):
            return _classify_connection(msg[len(prefix) :], event_type)
    if msg.startswith("Received disconnect from "):
        head, _, _ = msg[len("Received disconnect from ") :].partition(": ")
        ip_token, _, port_text = head.rpartition(" port ")
        classified = _Classified("connection.disconnect_received", protocol="ssh")
        ip, host = _endpoint(ip_token) if ip_token else (None, None)
        classified.ip = ip
        if host:
            classified.attrs["source_host"] = host
        if port_text.isdigit() and _port(port_text) is not None:
            classified.attrs["source_port"] = _port(port_text)
        return classified
    return None


def _classify_connection(rest: str, event_type: str) -> _Classified:
    attrs: dict = {}
    if rest.endswith(" [preauth]"):
        rest = rest.removesuffix(" [preauth]")
        attrs["preauth"] = True
    head, sep, port_text = rest.rpartition(" port ")
    classified = _Classified(event_type, protocol="ssh", attrs=attrs)
    if not sep or not port_text.isdigit():
        attrs["fields_not_extracted"] = True
        return classified
    who, _, ip_token = head.rpartition(" ")
    ip, host = _endpoint(ip_token)
    classified.ip = ip
    if host:
        attrs["source_host"] = host
    if _port(port_text) is not None:
        attrs["source_port"] = _port(port_text)
    for marker in ("authenticating user ", "invalid user ", "user "):
        if who.startswith(marker):
            classified.username = _clip(who[len(marker) :], MAX_USERNAME)
            if marker == "invalid user ":
                attrs["invalid_user"] = True
    return classified


def _classify_pam(msg: str) -> _Classified | None:
    if not msg.startswith("pam_unix("):
        return None
    if ":session): session " in msg and " for user " in msg:
        state = "opened" if ":session): session opened" in msg else "closed"
        after = msg.split(" for user ", 1)[1]
        by_index = after.find(" by ")
        user_part = after[:by_index] if by_index >= 0 else after
        attrs: dict = {}
        uid = UID_SUFFIX.search(user_part)
        if uid:
            attrs["uid"] = int(uid.group(1))
            user_part = user_part[: uid.start()]
        service = msg[len("pam_unix(") :].split(":", 1)[0]
        attrs["pam_service"] = _clip(service, 32)
        return _Classified(f"session.{state}", username=user_part.strip(), attrs=attrs)
    if ":auth): authentication failure" in msg:
        attrs = {}
        user = ""
        head, sep, tail = msg.rpartition(" user=")
        if sep:
            user = tail.strip()
        ip = None
        host_marker = head.find(" rhost=")
        if host_marker >= 0:
            token = head[host_marker + len(" rhost=") :].split(" ", 1)[0]
            if token:
                ip, host = _endpoint(token)
                if host:
                    attrs["source_host"] = host
        return _Classified("auth.pam_failure", username=user, ip=ip, attrs=attrs)
    return None


def _classify_sudo(msg: str) -> _Classified | None:
    user, sep, rest = msg.partition(" : ")
    user = user.strip()
    if not sep or not user or " " in user or len(user) > 64:
        return None
    match = SUDO_FULL.match(rest)
    attrs: dict = {}
    head = ""
    if match:
        head = match.group("head") or ""
        attrs.update(
            tty=_clip(match.group("tty"), 64),
            cwd=_clip(match.group("pwd"), 300),
            target_user=match.group("target"),
            command=_clip(match.group("cmd"), 500),
        )
    else:
        head = rest.split(" ; ", 1)[0]
        attrs["fields_not_extracted"] = True
    attempts = re.match(r"^(\d{1,4}) incorrect password attempts?$", head)
    if attempts:
        attrs["attempts"] = int(attempts.group(1))
        return _Classified("privilege.sudo_auth_failure", username=user, attrs=attrs)
    if head.startswith("user NOT in sudoers") or head.startswith("command not allowed"):
        return _Classified("privilege.sudo_denied", username=user, attrs=attrs)
    if match:
        return _Classified("privilege.sudo_command", username=user, attrs=attrs)
    return None


class AuthLogParser:
    """Stateless apart from the ParseContext passed in (one context per file)."""

    name = "auth_log"

    def parse(self, line: str, ctx: ParseContext) -> ParsedEvent | ParseFailureInfo:
        iso = ISO.match(line)
        if iso:
            event_time, flags = self._iso_time(iso, ctx)
            if event_time is None:
                return ParseFailureInfo("invalid_timestamp")
            host, rest = iso.group("host"), iso.group("rest")
        else:
            trad = TRADITIONAL.match(line)
            if not trad:
                return ParseFailureInfo("unrecognized_envelope")
            event_time, flags = self._traditional_time(trad, ctx)
            if event_time is None:
                return ParseFailureInfo(flags["failure"])
            host, rest = trad.group("host"), trad.group("rest")

        tag = TAG.match(rest)
        process, pid, msg = ("", None, rest)
        if tag:
            process, msg = tag.group("proc"), tag.group("msg")
            pid = int(tag.group("pid")) if tag.group("pid") else None

        classified = self._classify(process, msg)
        category, severity = EVENT_TYPES[classified.event_type]
        attrs = dict(classified.attrs)
        attrs.update(flags)
        return ParsedEvent(
            event_time=event_time,
            hostname=host,
            process=process,
            pid=pid,
            username=classified.username,
            source_ip=classified.ip,
            protocol=classified.protocol,
            category=category,
            event_type=classified.event_type,
            severity=severity,
            message=msg,
            attributes=attrs,
        )

    # -- classification -------------------------------------------------------------------
    @staticmethod
    def _classify(process: str, msg: str) -> _Classified:
        found = _classify_pam(msg)
        if found is None and process.startswith("sshd"):
            found = _classify_sshd(msg)
        if found is None and process == "sudo":
            found = _classify_sudo(msg)
        if found is None and not process:
            repeated = REPEATED.match(msg)
            if repeated:
                found = _Classified(
                    "log.repeated_message", attrs={"repeat_count": int(repeated.group(1))}
                )
        return found or _Classified("log.unclassified")

    # -- timestamps -----------------------------------------------------------------------
    @staticmethod
    def _iso_time(match: re.Match, ctx: ParseContext):
        text = match.group("base") + (match.group("frac") or "")[:7]
        zone = match.group("tz")
        flags: dict = {}
        try:
            if zone:
                text += "+00:00" if zone == "Z" else zone
                return datetime.fromisoformat(text).astimezone(UTC), flags
            return ctx.localize(datetime.fromisoformat(text))
        except ValueError:
            return None, flags

    @staticmethod
    def _traditional_time(match: re.Match, ctx: ParseContext):
        month = MONTHS.get(match.group("mon"))
        if month is None:
            return None, {"failure": "invalid_timestamp"}
        if ctx.year is None:
            return None, {"failure": "year_required"}
        ctx.note_month(month)
        try:
            naive = datetime(
                ctx.year,
                month,
                int(match.group("day")),
                int(match.group("hh")),
                int(match.group("mm")),
                int(match.group("ss")),
            )
        except ValueError:
            return None, {"failure": "invalid_timestamp"}
        return ctx.localize(naive)
