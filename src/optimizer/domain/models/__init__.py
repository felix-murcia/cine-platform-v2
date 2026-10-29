"""Modelos del dominio de optimización"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID


@dataclass
class OptimizationJob:
    """Trabajo de optimización"""
    id: UUID = UUID(int=0)
    movie_id: UUID = UUID(int=0)
    status: str = "queued"
    profile: str = ""
    created_at: datetime = datetime.now()
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result_file_path: Optional[str] = None
    error_message: Optional[str] = None

    # ---- Métodos de actualización (M-002: sin setattr fuera del dominio) ----

    def update_status(self, value: str) -> None:
        self.status = value or "queued"

    def start(self) -> None:
        from datetime import datetime
        self.started_at = datetime.now()
        self.status = "started"

    def complete(self, result_file_path: str) -> None:
        from datetime import datetime
        self.completed_at = datetime.now()
        self.result_file_path = result_file_path
        self.status = "completed"

    def set_error(self, error_message: str) -> None:
        from datetime import datetime
        self.completed_at = datetime.now()
        self.error_message = error_message
        self.status = "failed"