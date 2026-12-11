from .authlog import AuthLogParser
from .base import ParseContext, ParsedEvent, ParseFailureInfo

PARSERS = {AuthLogParser.name: AuthLogParser()}


def get_parser(log_type: str):
    try:
        return PARSERS[log_type]
    except KeyError:
        raise ValueError(f"No parser for log type {log_type!r}") from None


__all__ = ["PARSERS", "ParseContext", "ParseFailureInfo", "ParsedEvent", "get_parser"]
