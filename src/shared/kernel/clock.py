"""Único origen de la hora actual: siempre UTC y con zona."""

from datetime import UTC, datetime


def utcnow() -> datetime:
    return datetime.now(UTC)
