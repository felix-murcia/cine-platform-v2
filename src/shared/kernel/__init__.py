"""Shared kernel components"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, TypeVar, Generic

from src.shared.kernel.media_type import MediaType

T = TypeVar('T')


class Entity(ABC):
    """Clase base para entidades del dominio"""
    pass


class ValueObject(ABC):
    """Clase base para objetos de valor"""
    pass


class UseCase(ABC):
    """Clase base para casos de uso"""
    @abstractmethod
    def execute(self, *args: Any, **kwargs: Any) -> Any:
        raise NotImplementedError


class Port(ABC):
    """Clase base para puertos"""
    pass


__all__ = [
    "Entity",
    "ValueObject",
    "UseCase",
    "Port",
    "MediaType",
]