"""Modelos SQLAlchemy de todos los bounded contexts"""

from src.catalog.adapters.persistence.movie_model import MovieModel
from src.catalog.adapters.persistence.serie_model import EpisodeModel, SerieModel
from src.comments.adapters.persistence.comment_model import CommentModel
from src.optimizer.adapters.persistence.optimization_history_model import (
    OptimizationHistoryModel,
)
from src.optimizer.adapters.persistence.optimization_job_model import (
    OptimizationJobModel,
)
from src.player.adapters.persistence.progress_model import ProgressModel
from src.proposals.adapters.persistence.proposal_model import ProposalModel
from src.shared.persistence.base import Base
from src.user.adapters.persistence.refresh_token_model import RefreshTokenModel
from src.user.adapters.persistence.user_model import UserModel
from src.watchlist.adapters.persistence.watchlist_models import (
    FavoriteModel,
    WatchHistoryModel,
)

__all__ = [
    "Base",
    "CommentModel",
    "EpisodeModel",
    "FavoriteModel",
    "MovieModel",
    "OptimizationHistoryModel",
    "OptimizationJobModel",
    "ProgressModel",
    "ProposalModel",
    "RefreshTokenModel",
    "SerieModel",
    "UserModel",
    "WatchHistoryModel",
]
