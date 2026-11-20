"""Shared kernel components"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Generic, Optional, TypeVar

from src.shared.kernel.media_type import MediaType

T = TypeVar("T")


class Entity(ABC):
    """Clase base para entidades del dominio"""


class ValueObject(ABC):
    """Clase base para objetos de valor"""


class UseCase(ABC):
    """Clase base para casos de uso"""

    @abstractmethod
    def execute(self, *args: Any, **kwargs: Any) -> Any:
        raise NotImplementedError


class Port(ABC):
    """Clase base para puertos"""


__all__ = [
    "Entity",
    "MediaType",
    "Port",
    "UseCase",
    "ValueObject",
]
