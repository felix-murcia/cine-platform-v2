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