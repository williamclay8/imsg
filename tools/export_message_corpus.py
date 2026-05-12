#!/usr/bin/env python3
"""Export a sanitized corpus of the user's outgoing Messages text.

The script opens ~/Library/Messages/chat.db read-only and writes JSONL records
containing only timestamp and redacted text. It intentionally omits chat IDs,
handles, recipients, and any other conversation identifiers.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import quote


UTC = timezone.utc
APPLE_EPOCH = datetime(2001, 1, 1, tzinfo=UTC)
DEFAULT_DB = Path("~/Library/Messages/chat.db").expanduser()
DEFAULT_OUTPUT = Path("message_corpus.jsonl")
DEFAULT_MIN_CHARS = 8

EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
URL_RE = re.compile(r"\b(?:https?|ftp|file)://[^\s<>()]+|(?:www\.)[^\s<>()]+", re.IGNORECASE)
PHONE_RE = re.compile(
    r"(?<!\w)(?:\+?1[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}(?!\w)"
)
PATH_RE = re.compile(r"(?<!\w)(?:~|/(?:Users|Volumes|private|tmp|var|etc|opt|usr))/[^\s'\"<>]+")
WHITESPACE_RE = re.compile(r"\s+")
PRINTABLE_RUN_RE = re.compile(rb"[\x09\x0a\x0d\x20-\x7e]{4,}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export outgoing iMessage/SMS text to sanitized JSONL for style analysis."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB,
        help=f"Messages database path. Defaults to {DEFAULT_DB}.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Destination JSONL path. Defaults to {DEFAULT_OUTPUT}.",
    )
    parser.add_argument("--limit", type=int, help="Maximum number of exported messages.")
    parser.add_argument("--days", type=int, help="Only include messages from the last N days.")
    parser.add_argument(
        "--min-chars",
        type=int,
        default=DEFAULT_MIN_CHARS,
        help=f"Skip messages shorter than this after redaction. Defaults to {DEFAULT_MIN_CHARS}.",
    )
    return parser.parse_args()


def open_readonly(db_path: Path) -> sqlite3.Connection:
    expanded = db_path.expanduser().resolve()
    uri = f"file:{quote(str(expanded))}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def apple_timestamp_to_iso(value: int | float | None) -> str | None:
    if value is None:
        return None

    try:
        raw = int(value)
    except (TypeError, ValueError, OverflowError):
        return None

    if raw <= 0:
        return None

    # Messages has used Apple-epoch seconds historically, but modern chat.db
    # stores nanoseconds. Accept common resolutions for portability.
    if raw > 10**17:
        seconds = raw / 1_000_000_000
    elif raw > 10**14:
        seconds = raw / 1_000_000
    elif raw > 10**11:
        seconds = raw / 1_000
    else:
        seconds = raw

    try:
        return (APPLE_EPOCH + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")
    except (OverflowError, ValueError):
        return None


def cutoff_for_days(days: int | None) -> int | None:
    if days is None:
        return None
    if days < 0:
        raise ValueError("--days must be non-negative")
    cutoff = datetime.now(UTC) - timedelta(days=days)
    return int((cutoff - APPLE_EPOCH).total_seconds() * 1_000_000_000)


def clean_text(text: str) -> str:
    cleaned = text.replace("\u2028", "\n").replace("\u2029", "\n")
    cleaned = WHITESPACE_RE.sub(" ", cleaned)
    return cleaned.strip()


def redact_sensitive(text: str) -> str:
    redacted = URL_RE.sub("[URL]", text)
    redacted = EMAIL_RE.sub("[EMAIL]", redacted)
    redacted = PHONE_RE.sub("[PHONE]", redacted)
    redacted = PATH_RE.sub("[PATH]", redacted)
    return clean_text(redacted)


def attributed_body_to_text(blob: bytes | memoryview | None) -> str | None:
    if not blob:
        return None

    data = bytes(blob)
    candidates: list[str] = []

    for encoding in ("utf-8", "utf-16-le", "utf-16-be"):
        decoded = data.decode(encoding, errors="ignore")
        normalized = clean_text(decoded.replace("\x00", " "))
        if normalized:
            candidates.extend(extract_readable_fragments(normalized))

    for match in PRINTABLE_RUN_RE.finditer(data):
        decoded = match.group(0).decode("utf-8", errors="ignore")
        candidates.extend(extract_readable_fragments(decoded))

    filtered = [candidate for candidate in candidates if looks_like_message_text(candidate)]
    if not filtered:
        return None

    return max(filtered, key=lambda item: (len(item), item.count(" ")))


def extract_readable_fragments(text: str) -> Iterable[str]:
    separators = (
        "NSString",
        "NSDictionary",
        "NSObject",
        "NSAttribute",
        "NSColor",
        "NSFont",
        "NSNumber",
        "streamtyped",
    )
    fragments = [text]
    for separator in separators:
        next_fragments: list[str] = []
        for fragment in fragments:
            next_fragments.extend(fragment.split(separator))
        fragments = next_fragments

    for fragment in fragments:
        cleaned = clean_text(fragment)
        cleaned = cleaned.strip("\x00\x01\x02\x03\x04\x05\x06\x07\x08")
        if cleaned:
            yield cleaned


def looks_like_message_text(text: str) -> bool:
    if len(text) < 4:
        return False
    if "\ufffd" in text:
        return False
    letters_or_numbers = sum(char.isalnum() for char in text)
    return letters_or_numbers >= max(2, len(text) // 5)


def query_messages(
    conn: sqlite3.Connection, *, limit: int | None, days: int | None
) -> list[tuple[int | None, str | None, bytes | None]]:
    where = ["is_from_me = 1", "(text IS NOT NULL OR attributedBody IS NOT NULL)"]
    params: list[int] = []

    cutoff = cutoff_for_days(days)
    if cutoff is not None:
        where.append("date >= ?")
        params.append(cutoff)

    sql = f"""
        SELECT date, text, attributedBody
        FROM message
        WHERE {" AND ".join(where)}
        ORDER BY date DESC, ROWID DESC
    """

    if limit is not None:
        if limit < 0:
            raise ValueError("--limit must be non-negative")
        sql += " LIMIT ?"
        params.append(limit)

    rows = conn.execute(sql, params).fetchall()
    return list(reversed(rows))


def export_corpus(args: argparse.Namespace) -> int:
    if args.min_chars < 0:
        raise ValueError("--min-chars must be non-negative")

    output = args.output.expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)

    written = 0
    with open_readonly(args.db) as conn, output.open("w", encoding="utf-8") as handle:
        for date_value, text_value, attributed_body in query_messages(
            conn, limit=args.limit, days=args.days
        ):
            text = text_value if text_value else attributed_body_to_text(attributed_body)
            if not text:
                continue

            sanitized = redact_sensitive(clean_text(text))
            if len(sanitized) < args.min_chars:
                continue

            record = {
                "timestamp": apple_timestamp_to_iso(date_value),
                "text": sanitized,
            }
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
            written += 1

    return written


def main() -> int:
    args = parse_args()
    try:
        written = export_corpus(args)
    except sqlite3.Error as error:
        print(
            "Unable to read Messages database. Grant Full Disk Access to this terminal "
            f"or runner, then retry. SQLite error: {error}",
            file=sys.stderr,
        )
        return 1
    except (OSError, ValueError) as error:
        print(f"Export failed: {error}", file=sys.stderr)
        return 1

    print(f"Wrote {written} sanitized outgoing messages to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
