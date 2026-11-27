"""Estado de los servicios externos."""

import logging
from collections.abc import Callable, Mapping

from src.administration.domain.models import ServiceStatus

logger = logging.getLogger(__name__)


class CheckServicesUseCase:
    def __init__(self, probes: Mapping[str, Callable[[], ServiceStatus]]):
        self._probes = probes

    def execute(self) -> dict[str, ServiceStatus]:
        return {name: self._check(name, probe) for name, probe in self._probes.items()}

    def _check(self, name: str, probe: Callable[[], ServiceStatus]) -> ServiceStatus:
        try:
            return probe()
        except Exception as error:
            # Solo se expone el tipo: el mensaje puede contener URLs o claves.
            logger.warning("[Admin] %s no disponible", name, exc_info=True)
            return ServiceStatus(False, type(error).__name__)
