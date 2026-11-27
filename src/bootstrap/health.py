"""Composición de las comprobaciones de salud del panel de administración."""

from collections.abc import Callable

from sqlalchemy.orm import Session

from src.administration.adapters.outgoing.health_probes import (
    database_status,
    disk_space,
    disk_status,
    ffmpeg_status,
    indexer_status,
    torrent_status,
)
from src.administration.domain.models import DiskSpace, ServiceStatus
from src.bootstrap import container
from src.shared import config

Probes = dict[str, Callable[[], ServiceStatus]]


def acquisition_probes(prowlarr_failure: str, jackett_failure: str) -> Probes:
    """Comprobaciones de Prowlarr, Jackett y Transmission."""
    return {
        "prowlarr": lambda: indexer_status(
            container.prowlarr_indexer, prowlarr_failure
        ),
        "jackett": lambda: indexer_status(container.jackett_indexer, jackett_failure),
        "transmission": lambda: torrent_status(container.torrent_client),
    }


def service_probes(session: Session) -> Probes:
    return {
        **acquisition_probes("No responde /ping", "No responde /"),
        "database": lambda: database_status(session),
        "disk": lambda: disk_status(config.MOVIES_FOLDER),
        "ffmpeg": lambda: ffmpeg_status(config.FFMPEG_API_URL),
    }


def library_disk_space() -> DiskSpace:
    return disk_space(config.MOVIES_FOLDER)
