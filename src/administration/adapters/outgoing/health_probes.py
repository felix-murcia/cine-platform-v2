"""Comprobaciones de salud de los servicios externos."""

import shutil
from collections.abc import Callable

import requests
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.administration.domain.models import DiskSpace, ServiceStatus, format_bytes


def disk_space(folder: str) -> DiskSpace:
    usage = shutil.disk_usage(folder)
    return DiskSpace(total=usage.total, used=usage.used, free=usage.free)


def disk_status(folder: str) -> ServiceStatus:
    usage = shutil.disk_usage(folder)
    free_percent = (usage.free / usage.total) * 100 if usage.total > 0 else 0
    return ServiceStatus(
        free_percent > 5,
        f"Libre: {format_bytes(usage.free)} / {format_bytes(usage.total)} "
        f"({round(free_percent, 1)}% libre)",
    )


def database_status(session: Session) -> ServiceStatus:
    session.execute(text("SELECT 1"))
    return ServiceStatus(True, "Conexión establecida")


def torrent_status(client: Callable) -> ServiceStatus:
    return ServiceStatus(True, f"{len(client().get_torrents())} torrents en cola")


def indexer_status(indexer: Callable, failure: str) -> ServiceStatus:
    if indexer().health():
        return ServiceStatus(True, "Operativo")
    return ServiceStatus(False, failure)


def ffmpeg_status(url: str) -> ServiceStatus:
    ok = requests.get(f"{url}/health", timeout=5).ok
    # Sin /health: basta con que la raíz no devuelva un error de servidor.
    ok = ok or requests.get(url, timeout=5).status_code < 500
    return ServiceStatus(ok, "Operativo" if ok else "No disponible")
