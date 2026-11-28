"""Caso de uso: estimar a partir de un fichero o de una película."""

from src.optimizer.application.use_cases.estimate_optimization import (
    EstimateOptimizationUseCase,
)
from src.optimizer.domain.ports.out.media import IMoviePaths


class EstimateMediaOptimizationUseCase:
    def __init__(self, movies: IMoviePaths, estimator: EstimateOptimizationUseCase):
        self._movies = movies
        self._estimator = estimator

    def execute(
        self, file_path: str | None, movie_id: str | None, profile: str
    ) -> tuple[int, str] | None:
        """Estimación y ruta usada; None si la película no tiene archivo."""
        if not file_path:
            movie = self._movies.get_by_id(movie_id or "")
            if movie is None or not movie.path:
                return None
            file_path = movie.path
        estimated = self._estimator.execute(file_path=file_path, profile=profile)
        return estimated, file_path
