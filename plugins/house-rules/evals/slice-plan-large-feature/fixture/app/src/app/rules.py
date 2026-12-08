"""Rule table: a document is recent when it is at most `MAX_AGE_DAYS` old."""

from __future__ import annotations

from datetime import date

from app.reader import Document

MAX_AGE_DAYS = 30


def is_recent(document: Document, today: date) -> bool:
    return (today - document.taken).days <= MAX_AGE_DAYS
