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
    input_path: Optional[str] = None
    output_path: Optional[str] = None
    torrent_id: Optional[str] = None
    api_process_id: Optional[str] = None
    filename: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result_file_path: Optional[str] = None
    error_message: Optional[str] = None
    progress: float = 0.0
    eta: Optional[int] = None

    # ---- Métodos de actualización (M-002: sin setattr fuera del dominio) ----

    def update_status(self, value: str) -> None:
        self.status = value or "queued"

    def update_progress(self, value: float) -> None:
        """Actualiza el progreso (0-100), clampeado al rango valido."""
        try:
            v = float(value)
        except (TypeError, ValueError):
            v = 0.0
        self.progress = min(100.0, max(0.0, v))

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

    def reset_for_resume(self) -> None:
        """Limpia el estado de una ejecución previa antes de reanudar el trabajo.

        Descarta el api_process_id del intento anterior (puede apuntar a un
        proceso muerto), reinicia progreso/ETA, borra el error y deja el
        trabajo listo para volver a encolarse.
        """
        self.api_process_id = None
        self.progress = 0.0
        self.eta = None
        self.error_message = None
        self.result_file_path = None
        self.completed_at = None
        self.status = "queued"