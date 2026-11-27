"""Router agregador de la API v1"""

from fastapi import APIRouter

from src.administration.adapters.incoming.admin import router as admin_router
from src.catalog.adapters.incoming.catalog import router as catalog_router
from src.comments.adapters.incoming.comments import router as comments_router
from src.download.adapters.incoming.download import router as download_router
from src.optimizer.adapters.incoming.optimizer import router as optimizer_router
from src.optimizer.adapters.incoming.optimizer_history import (
    router as optimizer_history_router,
)
from src.player.adapters.incoming.cast import router as cast_router
from src.player.adapters.incoming.player import router as player_router
from src.player.adapters.incoming.stream import router as stream_router
from src.proposals.adapters.incoming.proposals import router as proposals_router
from src.search.adapters.incoming.search import router as search_router
from src.user.adapters.incoming.user import router as user_router
from src.watchlist.adapters.incoming.watchlist import router as watchlist_router

router = APIRouter(prefix="/api/v1")

router.include_router(catalog_router)
router.include_router(user_router)
router.include_router(player_router)
router.include_router(stream_router)
router.include_router(watchlist_router)
router.include_router(comments_router)
router.include_router(optimizer_router)
router.include_router(optimizer_history_router)
router.include_router(admin_router)
router.include_router(proposals_router)
router.include_router(search_router)
router.include_router(download_router)
router.include_router(cast_router)

__all__ = ["router"]
