"""
Cine Platform V2 - Configuration
Environment variables configuration
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base directories
BASE_DIR = Path(__file__).parent.parent.parent
SRC_DIR = BASE_DIR / "src"
FRONTEND_DIR = BASE_DIR / "frontend"

# Application configuration
APP_ENV = os.getenv("APP_ENV", "production")
DEBUG = os.getenv("DEBUG", "False") == "True"
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "")

# PostgreSQL connection pool settings
DB_POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "10"))
DB_MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "5"))

# Redis configuration
REDIS_URL = os.getenv("REDIS_URL", "")
CACHE_TTL = int(os.getenv("CACHE_TTL", "300"))

# OAuth2 configuration
OAUTH2_URL = os.getenv("OAUTH2_URL", "")
OAUTH2_CLIENT_ID = os.getenv("OAUTH2_CLIENT_ID", "dev-client-id")
OAUTH2_CLIENT_SECRET = os.getenv("OAUTH2_CLIENT_SECRET", "dev-client-secret")
# URL del servidor OAuth2 alcanzable desde el navegador. En Docker la URL
# interna (nombre de servicio) no resuelve desde el host.
PUBLIC_OAUTH2_URL = os.getenv("PUBLIC_OAUTH2_URL", OAUTH2_URL)
# A dónde vuelve el navegador tras autorizar (callback del frontend).
OAUTH2_REDIRECT_URI = os.getenv("OAUTH2_REDIRECT_URI", "")

# OAuth2 endpoints (Keycloak/Spring compatible)
# Si OAUTH2_URL ya incluye /oauth2, usar endpoints sin prefijo: /authorize
OAUTH2_AUTHORIZE_ENDPOINT = os.getenv("OAUTH2_AUTHORIZE_ENDPOINT", "/authorize")
OAUTH2_TOKEN_ENDPOINT = os.getenv("OAUTH2_TOKEN_ENDPOINT", "/token")
OAUTH2_USERINFO_ENDPOINT = os.getenv("OAUTH2_USERINFO_ENDPOINT", "/userinfo")
OAUTH2_REVOKE_ENDPOINT = os.getenv("OAUTH2_REVOKE_ENDPOINT", "/revoke")

# Session cookie configuration (support SESSION_COOKIE_* aliases)
COOKIE_SECURE = (
    os.getenv("SESSION_COOKIE_SECURE", os.getenv("COOKIE_SECURE", "True")) == "True"
)
COOKIE_SAMESITE = os.getenv(
    "SESSION_COOKIE_SAMESITE", os.getenv("COOKIE_SAMESITE", "Lax")
)
COOKIE_DOMAIN = os.getenv("SESSION_COOKIE_DOMAIN", os.getenv("COOKIE_DOMAIN", None))
COOKIE_NAME = "cine_access_token"
ACCESS_TOKEN_TTL_MINUTES = int(os.getenv("ACCESS_TOKEN_TTL_MINUTES", "15"))

# URL del frontend para las redirecciones (callback, logout).
PUBLIC_FRONTEND_URL = os.getenv("PUBLIC_FRONTEND_URL", "")
# URL del backend vista desde la red local; las TV la necesitan para el cast.
CAST_PUBLIC_BASE_URL = os.getenv("CAST_PUBLIC_BASE_URL", "")
# IP de los Chromecast, separadas por comas; vacío: se descubren por mDNS.
CAST_CHROMECAST_HOSTS = os.getenv("CAST_CHROMECAST_HOSTS", "")

# Refresh token configuration (opaco, Fase 8 de Sprint A)
REFRESH_TOKEN_TTL_DAYS = int(os.getenv("REFRESH_TOKEN_TTL_DAYS", "7"))
# Desde el inicio de sesión; después hay que volver a entrar por OAuth.
SESSION_MAX_AGE_DAYS = int(os.getenv("SESSION_MAX_AGE_DAYS", "1"))
REFRESH_COOKIE_NAME = "cine_refresh_token"
REFRESH_COOKIE_PATH = "/api/v1/users/auth"
# Token del proveedor OAuth2, solo para revocarlo al cerrar sesión.
PROVIDER_COOKIE_NAME = "cine_provider_token"

# Valor por defecto de desarrollo (no para produccion).
DEFAULT_SECRET_KEY = "dev-secret-key-change-in-production"

# Clave separada para firmar tokens de stream (ADR-018).
# NO se reutiliza SECRET_KEY (firma JWT de sesión). Si falta, falla explícito:
# no cae a SECRET_KEY.
STREAM_SIGNING_KEY = os.getenv(
    "STREAM_SIGNING_KEY", "dev-stream-key-change-in-production"
)
DEFAULT_STREAM_SIGNING_KEY = "dev-stream-key-change-in-production"

# Subtítulos (OpenSubtitles API + caché local de .vtt)
OPENSUBTITLES_API_KEY = os.getenv("OPENSUBTITLES_API_KEY", "")
SUBTITLE_CACHE_DIR = os.getenv("SUBTITLE_CACHE_DIR", "/tmp/cineplatform/subtitles")


# Valores publicados en el repositorio: nunca validos fuera de desarrollo.
_PUBLISHED_SECRETS = ("change-in-production", "dev_pass", "dev-secret", "dev-client")


def _require_secret(name: str, value: str) -> None:
    """Falla si, fuera de desarrollo, un secreto falta o es el de ejemplo."""
    if APP_ENV != "development" and (
        not value or any(published in value for published in _PUBLISHED_SECRETS)
    ):
        raise ValueError(
            f"{name} falta o usa el valor por defecto de desarrollo. "
            f"Define {name} en el entorno antes de arrancar."
        )


def validate_stream_signing_key() -> None:
    _require_secret("STREAM_SIGNING_KEY", STREAM_SIGNING_KEY)


# CSRF configuration (double-submit cookie, Fase 6 de Sprint A)
CSRF_COOKIE_NAME = "cine_csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"

# CORS configuration (credenciales => origenes explicitos, nunca '*')
_CORS_ALLOWED_ORIGINS_RAW = os.getenv("CORS_ALLOWED_ORIGINS", "")
CORS_ALLOWED_ORIGINS = [
    o.strip() for o in _CORS_ALLOWED_ORIGINS_RAW.split(",") if o.strip()
]
CORS_ALLOWED_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
CORS_ALLOWED_HEADERS = ["Authorization", "Content-Type", "X-CSRF-Token", "X-Request-ID"]


def validate_cors_config() -> None:
    """Valida la configuracion de CORS antes de arrancar el servidor.

    Fallo temprano si:
    - CORS_ALLOWED_ORIGINS esta vacio (sin orígenes permitidos con credenciales).
    - Contiene '*' (invalido combinado con allow_credentials=True).
    """
    if not CORS_ALLOWED_ORIGINS:
        raise ValueError(
            "CORS_ALLOWED_ORIGINS no puede estar vacio con allow_credentials=True. "
            "Define al menos un origen explícito, ej. http://localhost:3000"
        )
    if "*" in CORS_ALLOWED_ORIGINS:
        raise ValueError(
            "CORS_ALLOWED_ORIGINS no puede contener '*' con allow_credentials=True. "
            "Usa origenes explícitos."
        )


# IMDB LANGUAGE (used by IMDBMetadataAdapter)
IMDB_LANGUAGE = os.getenv("IMDB_LANGUAGE", "")

# Servicios externos (ADR-032): sus direcciones solo viven en el entorno.
IMDB_GRAPHQL_URL = os.getenv("IMDB_GRAPHQL_URL", "")
IMDB_SUGGESTIONS_URL = os.getenv("IMDB_SUGGESTIONS_URL", "")
IMDB_ORIGIN = os.getenv("IMDB_ORIGIN", "")
OPENSUBTITLES_API_URL = os.getenv("OPENSUBTITLES_API_URL", "")
TMDB_API_URL = os.getenv("TMDB_API_URL", "")
TMDB_IMAGE_URL = os.getenv("TMDB_IMAGE_URL", "")
# Plantilla de la página del tráiler; {key} es el identificador del vídeo.
TRAILER_WATCH_URL = os.getenv("TRAILER_WATCH_URL", "")
# Token de lectura de TMDB. Opcional: sin él solo se consulta IMDb (ADR-033).
ACCESS_TOKEN_TMDB_KEY = os.getenv("ACCESS_TOKEN_TMDB_KEY", "")


# FFmpeg API configuration
FFMPEG_API_URL = os.getenv("FFMPEG_API_URL", "")
FFMPEG_API_KEY = os.getenv("FFMPEG_API_KEY", "dev-ffmpeg-key")

# External services - Torrent stack (torrent-manager-net)
PROWLARR_URL = os.getenv("PROWLARR_URL")
PROWLARR_API_KEY = os.getenv("PROWLARR_API_KEY", "dev-prowlarr-key")
PROWLARR_ENABLED = os.getenv("PROWLARR_ENABLED", "true") == "true"
JACKETT_URL = os.getenv("JACKETT_URL")
JACKETT_API_KEY = os.getenv("JACKETT_API_KEY", "dev-jackett-key")
JACKETT_ENABLED = os.getenv("JACKETT_ENABLED", "true") == "true"
TRANSMISSION_URL = os.getenv("TRANSMISSION_URL")
TRANSMISSION_USER = os.getenv("TRANSMISSION_USER", "")
TRANSMISSION_PASS = os.getenv("TRANSMISSION_PASS", "dev-transmission-pass")

# Media folders
MOVIES_FOLDER = os.getenv("MOVIES_FOLDER", "/mnt/DATA_2TB/audiovisual/mkv")
SERIES_FOLDER = os.getenv("SERIES_FOLDER", "/mnt/DATA_2TB/audiovisual/series")
ADMIN_FOLDER = os.getenv("ADMIN_FOLDER", "/mnt/DATA_2TB/audiovisual/admin")
DOWNLOADS_FOLDER = os.getenv("DOWNLOADS_FOLDER", "/downloads")

# Categoría por defecto para descargas de torrents (evita string mágico duplicado).
DOWNLOAD_CATEGORY_DEFAULT = "Películas"


_REQUIRED_ADDRESSES = (
    "DATABASE_URL",
    "REDIS_URL",
    "OAUTH2_URL",
    "PUBLIC_OAUTH2_URL",
    "OAUTH2_REDIRECT_URI",
    "PUBLIC_FRONTEND_URL",
    "FFMPEG_API_URL",
    "IMDB_GRAPHQL_URL",
    "IMDB_SUGGESTIONS_URL",
    "IMDB_ORIGIN",
    "OPENSUBTITLES_API_URL",
    "TMDB_API_URL",
    "TMDB_IMAGE_URL",
    "TRAILER_WATCH_URL",
)


def validate_addresses() -> None:
    """Falla si falta alguna dirección: no hay valores por defecto (ADR-032)."""
    missing = [name for name in _REQUIRED_ADDRESSES if not globals()[name]]
    if missing:
        raise ValueError(f"Faltan variables de entorno: {', '.join(missing)}")


def validate_secret_key() -> None:
    _require_secret("SECRET_KEY", SECRET_KEY)


def validate_secrets() -> None:
    """Valida todos los secretos obligatorios para arrancar."""
    validate_secret_key()
    validate_stream_signing_key()
    _require_secret("DATABASE_URL", DATABASE_URL)
    _require_secret("OAUTH2_CLIENT_SECRET", OAUTH2_CLIENT_SECRET)


# Token del scraper de Prometheus. Vacio: /metrics no se expone.
METRICS_TOKEN = os.getenv("METRICS_TOKEN", "")

# Carpetas donde se busca por nombre el vídeo que Transmission no sitúa.
DOWNLOAD_SEARCH_PATHS = (
    "/downloads/",
    "/downloads/complete/",
    "/downloads/incomplete/",
)
