"""Dependency injection container - Cine Platform V2.

Composes the service adapters (cached singletons). Repositories are built
by the Unit of Work, which shares one session per request.
"""

import logging
from functools import cache

from sqlalchemy.orm import Session

# ---- Session factory ----
from src.administration.adapters.persistence.admin_repository import (
    PostgresStatisticsSource,
)
from src.bootstrap.session import (
    discarded_session,  # noqa: F401 - lo usa scripts/
    new_session,
)
from src.catalog.adapters.outgoing.fallback_metadata import (
    FallbackMetadataAdapter,
)
from src.catalog.adapters.outgoing.imdb_client import IMDBMetadataAdapter
from src.catalog.adapters.outgoing.poster_service import PosterServiceAdapter
from src.catalog.adapters.outgoing.redis_catalog_cache_adapter import (
    RedisCatalogCacheAdapter,
)
from src.catalog.adapters.outgoing.tmdb_client import TMDBMetadataAdapter
from src.download.adapters.outgoing.category_folders import FilesystemCategoryFolders
from src.download.adapters.outgoing.transmission_client import TransmissionClientAdapter
from src.optimizer.adapters.outgoing.downloaded_files_remover import (
    DownloadedFilesRemover,
)
from src.optimizer.adapters.outgoing.encoder_service import EncoderService
from src.optimizer.adapters.outgoing.ffmpeg_api_client import FFmpegAPIClient
from src.optimizer.adapters.outgoing.ffmpeg_params import build_encode_params
from src.optimizer.adapters.outgoing.input_files import FilesystemInputFiles
from src.optimizer.adapters.outgoing.optimization_queue import OptimizationQueue
from src.optimizer.adapters.outgoing.optimized_library import FilesystemOptimizedLibrary
from src.optimizer.adapters.outgoing.thread_runner import ThreadRunner
from src.optimizer.adapters.persistence.download_trace_repository import (
    PostgresDownloadTraceRepository,
)
from src.optimizer.adapters.persistence.optimization_history_repository import (
    PostgresOptimizationHistoryRepository,
)
from src.optimizer.adapters.persistence.optimizer_repository import (
    PostgresOptimizationJobRepository,
)
from src.optimizer.application.services.torrent_optimizer_service import (
    TorrentOptimizerService,
)
from src.player.adapters.outgoing.cast.chromecast import (
    ChromecastPlayer,
    chromecast_discovery,
    discover_chromecasts,
)
from src.player.adapters.outgoing.cast.dlna import DlnaRenderer, discover_renderers
from src.player.adapters.outgoing.media_storage import FilesystemMediaStorage
from src.player.adapters.outgoing.stream_token_service import StreamTokenService
from src.player.adapters.outgoing.subtitles import (
    AlassSubtitleSyncAdapter,
    ChainedSubtitleService,
    FFmpegSubtitleExtractor,
    OpenSubtitlesAdapter,
)
from src.player.application.use_cases.casting import DeviceRegistry
from src.proposals.adapters.persistence.proposal_repository import (
    PostgresProposalRepository,
)
from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter
from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter
from src.shared.config import (
    CAST_CHROMECAST_HOSTS,
    DOWNLOAD_SEARCH_PATHS,
    DOWNLOADS_FOLDER,
    FFMPEG_API_KEY,
    FFMPEG_API_URL,
    JACKETT_API_KEY,
    JACKETT_URL,
    MOVIES_FOLDER,
    OAUTH2_AUTHORIZE_ENDPOINT,
    OAUTH2_CLIENT_ID,
    OAUTH2_CLIENT_SECRET,
    OAUTH2_REDIRECT_URI,
    OAUTH2_REVOKE_ENDPOINT,
    OAUTH2_TOKEN_ENDPOINT,
    OAUTH2_URL,
    OAUTH2_USERINFO_ENDPOINT,
    OPENSUBTITLES_API_KEY,
    PROWLARR_API_KEY,
    PROWLARR_URL,
    PUBLIC_OAUTH2_URL,
    REDIS_URL,
    SERIES_FOLDER,
    TRANSMISSION_PASS,
    TRANSMISSION_URL,
    TRANSMISSION_USER,
)

# ---- Repository implementations ---------------------------------------
from src.user.adapters.outgoing.auth_service import AuthService
from src.user.adapters.outgoing.jwt_service import JWTService

# ---- Service implementations ------------------------------------------
from src.user.adapters.outgoing.oauth2_client import OAuth2Client

logger = logging.getLogger(__name__)


def statistics_source(session: Session) -> PostgresStatisticsSource:
    return PostgresStatisticsSource(session)


def proposal_repository(session: Session) -> PostgresProposalRepository:
    return PostgresProposalRepository(session, auto_commit=False)


def optimization_job_repository(
    session: Session,
) -> PostgresOptimizationJobRepository:
    return PostgresOptimizationJobRepository(session, auto_commit=False)


def optimization_history_repository(
    session: Session,
) -> PostgresOptimizationHistoryRepository:
    return PostgresOptimizationHistoryRepository(session, auto_commit=False)


@cache
def dlna_devices() -> DeviceRegistry:
    return DeviceRegistry(discover_renderers)


@cache
def chromecast_devices() -> DeviceRegistry:
    return DeviceRegistry(
        chromecast_discovery(CAST_CHROMECAST_HOSTS, discover_chromecasts)
    )


def dlna_renderer() -> DlnaRenderer:
    return DlnaRenderer()


def chromecast_player() -> ChromecastPlayer:
    return ChromecastPlayer()


def stream_token_service() -> StreamTokenService:
    return StreamTokenService()


def subtitle_service() -> ChainedSubtitleService:
    """FFmpeg (pista embebida, sin red) con OpenSubtitles como respaldo."""
    return ChainedSubtitleService(
        ffmpeg_extractor=FFmpegSubtitleExtractor(),
        opensubtitles=OpenSubtitlesAdapter(api_key=OPENSUBTITLES_API_KEY or ""),
    )


def subtitle_synchronizer() -> AlassSubtitleSyncAdapter:
    return AlassSubtitleSyncAdapter()


def category_folders(base: str) -> FilesystemCategoryFolders:
    return FilesystemCategoryFolders(base)


def download_trace_repository(session: Session) -> PostgresDownloadTraceRepository:
    return PostgresDownloadTraceRepository(
        session, auto_commit=False, optimizer=torrent_optimizer_service()
    )


# ---- Service singletons -----------------------------------------------


@cache
def oauth2_client() -> OAuth2Client:
    return OAuth2Client(
        base_url=OAUTH2_URL,
        client_id=OAUTH2_CLIENT_ID,
        client_secret=OAUTH2_CLIENT_SECRET,
        redirect_uri=OAUTH2_REDIRECT_URI,
        public_base_url=PUBLIC_OAUTH2_URL,
        authorize_endpoint=OAUTH2_AUTHORIZE_ENDPOINT,
        token_endpoint=OAUTH2_TOKEN_ENDPOINT,
        userinfo_endpoint=OAUTH2_USERINFO_ENDPOINT,
        revoke_endpoint=OAUTH2_REVOKE_ENDPOINT,
    )


@cache
def jwt_service() -> JWTService:
    return JWTService()


@cache
def auth_service() -> AuthService:
    return AuthService(jwt_service=jwt_service())


@cache
def encoder_service() -> EncoderService:
    return EncoderService(base_url=FFMPEG_API_URL, api_key=FFMPEG_API_KEY)


@cache
def ffmpeg_api_client() -> FFmpegAPIClient:
    return FFmpegAPIClient(base_url=FFMPEG_API_URL, api_key=FFMPEG_API_KEY)


@cache
def optimized_library() -> FilesystemOptimizedLibrary:
    return FilesystemOptimizedLibrary(MOVIES_FOLDER)


@cache
def torrent_optimizer_service() -> TorrentOptimizerService:
    if not TRANSMISSION_URL:
        logger.warning("Transmission sin configurar para el optimizador")
    return TorrentOptimizerService(
        queue=optimization_queue(),
        api=ffmpeg_api_client(),
        files=FilesystemInputFiles(
            DOWNLOAD_SEARCH_PATHS,
            allowed_bases=[DOWNLOADS_FOLDER, MOVIES_FOLDER, SERIES_FOLDER],
        ),
        library=optimized_library(),
        encode_params=build_encode_params,
        # httpx.Client no es seguro entre hilos: uno por monitor
        monitor_client=lambda: FFmpegAPIClient(
            base_url=FFMPEG_API_URL, api_key=FFMPEG_API_KEY
        ),
        runner=ThreadRunner(),
        transmission_client=torrent_client() if TRANSMISSION_URL else None,
    )


@cache
def optimization_queue() -> OptimizationQueue:
    return OptimizationQueue(new_session)


@cache
def media_storage() -> FilesystemMediaStorage:
    return FilesystemMediaStorage(movies_base=MOVIES_FOLDER, series_base=SERIES_FOLDER)


@cache
def prowlarr_indexer() -> ProwlarrIndexerAdapter:
    return ProwlarrIndexerAdapter(base_url=PROWLARR_URL, api_key=PROWLARR_API_KEY)


@cache
def jackett_indexer() -> JackettIndexerAdapter:
    return JackettIndexerAdapter(base_url=JACKETT_URL, api_key=JACKETT_API_KEY)


@cache
def downloaded_files_remover() -> DownloadedFilesRemover:
    return DownloadedFilesRemover(
        download_root=DOWNLOADS_FOLDER, protected_roots=[MOVIES_FOLDER, SERIES_FOLDER]
    )


@cache
def torrent_client() -> TransmissionClientAdapter:
    return TransmissionClientAdapter(
        url=TRANSMISSION_URL, username=TRANSMISSION_USER, password=TRANSMISSION_PASS
    )


def _new_metadata_provider() -> FallbackMetadataAdapter:
    return FallbackMetadataAdapter(TMDBMetadataAdapter(), IMDBMetadataAdapter())


@cache
def metadata_provider() -> FallbackMetadataAdapter:
    return _new_metadata_provider()


@cache
def poster_service() -> PosterServiceAdapter:
    return PosterServiceAdapter()


def sync_clients() -> tuple[FallbackMetadataAdapter, PosterServiceAdapter]:
    """Clientes propios de una sincronización, que los cierra al terminar."""
    return _new_metadata_provider(), PosterServiceAdapter()


@cache
def catalog_cache():
    return RedisCatalogCacheAdapter(redis_url=REDIS_URL)
