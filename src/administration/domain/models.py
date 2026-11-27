"""Modelos del panel de administración."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ServiceStatus:
    ok: bool
    details: str


@dataclass(frozen=True)
class DiskSpace:
    total: int
    used: int
    free: int


def format_bytes(value: float) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    index = 0
    while value >= 1024 and index < len(units) - 1:
        value /= 1024
        index += 1
    return f"{value:.1f} {units[index]}"
