"""Turns one raw log line into a dict, and masks personal data before it reaches the LLM."""
import re

# Example: 2026-12-18 14:02:11,123 ERROR [payment] Gateway returned 502
LINE_RE = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:,\d{3})?)\s+"
    r"(?:(?P<level>DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL)\s+)?"
    r"(?:\[(?P<service>[\w-]+)\]\s*)?"
    r"(?P<message>.*)$"
)


def parse_line(line: str, line_no: int | None = None) -> dict:
    """Returns {timestamp, level, service, message, line_no}. Unknown parts are None.

    A line that does not start with a timestamp (for example a stack trace line)
    keeps its text in message so it is not lost.
    """
    line = line.rstrip("\n")
    m = LINE_RE.match(line)
    if not m:
        return {"timestamp": None, "level": None, "service": None,
                "message": line.strip(), "line_no": line_no}
    d = m.groupdict()
    if d["level"] == "WARNING":
        d["level"] = "WARN"
    d["message"] = d["message"].strip()
    d["line_no"] = line_no
    return d


EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
CARD_RE = re.compile(r"\b(?:\d[ -]?){13,16}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{9}(?!\d)")


def mask_pii(text: str) -> str:
    """Hide emails, card numbers and Indian mobile numbers before text goes to the LLM."""
    text = EMAIL_RE.sub("[EMAIL]", text)
    text = CARD_RE.sub("[CARD]", text)
    return PHONE_RE.sub("[PHONE]", text)


# LLMs often answer with typographic characters; turn them into plain ones for clean output.
PLAIN = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-",
                       "\u3010": "[", "\u3011": "]", "\u2018": "'", "\u2019": "'",
                       "\u201c": '"', "\u201d": '"', "\u202f": " ", "\u00a0": " "})


def plain(text: str) -> str:
    return text.translate(PLAIN)
