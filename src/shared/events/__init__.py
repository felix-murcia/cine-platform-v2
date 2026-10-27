"""Eventos de dominio"""
from abc import ABC, abstractmethod
from typing import Any, List, Dict
from dataclasses import dataclass
from datetime import datetime


@dataclass
class DomainEvent:
    """Evento de dominio"""
    event_type: str
    payload: Dict[str, Any]
    timestamp: datetime = datetime.now()


class EventDispatcher:
    """Dispatcher de eventos de dominio"""
    def __init__(self):
        self._handlers: Dict[str, List[callable]] = {}

    def subscribe(self, event_type: str, handler: callable):
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def dispatch(self, event: DomainEvent):
        handlers = self._handlers.get(event.event_type, [])
        for handler in handlers:
            handler(event)