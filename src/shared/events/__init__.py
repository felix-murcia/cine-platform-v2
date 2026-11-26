"""Eventos de dominio"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.shared.kernel.clock import utcnow


@dataclass
class DomainEvent:
    """Evento de dominio"""

    event_type: str
    payload: dict[str, Any]
    timestamp: datetime = field(default_factory=utcnow)


class EventDispatcher:
    """Dispatcher de eventos de dominio"""

    def __init__(self):
        self._handlers: dict[str, list[callable]] = {}

    def subscribe(self, event_type: str, handler: callable):
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def dispatch(self, event: DomainEvent):
        handlers = self._handlers.get(event.event_type, [])
        for handler in handlers:
            handler(event)
