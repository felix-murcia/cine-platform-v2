"""Estadísticas del panel de administración."""

import logging
from collections.abc import Callable

from src.administration.domain.models import DiskSpace, format_bytes
from src.administration.domain.ports import StatisticsSource

logger = logging.getLogger(__name__)


def _storage_status(percent: float) -> str:
    if percent > 90:
        return "danger"
    return "warn" if percent > 70 else "ok"


class GetAdminStatsUseCase:
    """Cada métrica es independiente: si una falla, el resto se entrega."""

    def __init__(self, source: StatisticsSource, disk_space: Callable[[], DiskSpace]):
        self._source = source
        self._disk_space = disk_space

    def execute(self) -> dict:
        stats = {
            "success": True,
            "movies": 0,
            "series": 0,
            "users": 0,
            "storage_used": "0 B",
            "storage_total": "0 B",
            "storage_percent": 0,
            "storage_status": "ok",
            "optimizations": 0,
            "compression_ratio": None,
        }
        metrics = {
            "movies": lambda: {"movies": self._source.count_movies()},
            "series": lambda: {"series": self._source.count_series()},
            "users": lambda: {"users": self._source.count_users()},
            "optimizations": lambda: {
                "optimizations": self._source.count_completed_optimizations()
            },
            "storage": self._storage,
        }
        for name, read in metrics.items():
            try:
                stats.update(read())
            except Exception:
                logger.warning("Error obteniendo %s", name, exc_info=True)
        return stats

    def _storage(self) -> dict:
        disk = self._disk_space()
        percent = (disk.used / disk.total) * 100 if disk.total > 0 else 0
        return {
            "storage_used": format_bytes(disk.used),
            "storage_total": format_bytes(disk.total),
            "storage_percent": round(percent, 1),
            "storage_status": _storage_status(percent),
        }
