"""Tareas en segundo plano con hilos del proceso."""

import threading
from collections.abc import Callable

from src.optimizer.domain.ports.out.engine import IBackgroundRunner


class ThreadRunner(IBackgroundRunner):
    def run(self, task: Callable[..., None], *args: object) -> None:
        threading.Thread(target=task, args=args, daemon=True).start()
