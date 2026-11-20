"""Modelos del dominio de recomendaciones"""

from dataclasses import dataclass
from typing import List, Optional
from uuid import UUID

from src.catalog.domain.models import Movie


@dataclass
class Recommendation:
    """Resultado de recomendación"""

    movie: Movie
    score: float = 0.0
    reason: str = ""
    explanation: str = ""
