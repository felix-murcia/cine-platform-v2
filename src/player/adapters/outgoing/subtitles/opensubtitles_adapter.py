"""
Adaptador de salida - Descarga de subtítulos desde OpenSubtitles API.

Usa la API pública de OpenSubtitles (api.opensubtitles.com) para buscar,
descargar y convertir a WebVTT los subtítulos de una película/episodio.
Requiere OPENSUBTITLES_API_KEY. Si no hay clave, devuelve None (sin fallar).
"""

import hashlib
import logging
import os
import re
from collections.abc import Callable

import requests

from src.player.domain.ports.out.services.subtitle_service import (
    ISubtitleSource,
)

logger = logging.getLogger(__name__)

_API_BASE = "https://api.opensubtitles.com/api/v1"
_USER_AGENT = "cine-platform v2.0"

# Metadatos resueltos por el caller (catálogo local) o extraídos del nombre
# del archivo como fallback.
MetadataResolver = Callable[[str], tuple[str | None, str | None, int | None]]


class OpenSubtitlesAdapter(ISubtitleSource):
    """Descarga subtítulos reales de OpenSubtitles (no inventa contenido)."""

    def __init__(
        self,
        api_key: str,
        metadata_resolver: MetadataResolver | None = None,
    ):
        self._api_key = api_key.strip() if api_key else ""
        self._metadata_resolver = metadata_resolver
        self._headers = {
            "Api-Key": self._api_key,
            "User-Agent": _USER_AGENT,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def get_or_extract(
        self,
        file_path: str,
        language: str | None,
        cache_dir: str,
        imdb_id: str | None = None,
        title: str | None = None,
        year: int | None = None,
    ) -> str | None:
        """Busca en caché; si no, consulta OpenSubtitles y guarda el .vtt.

        Si se proveen imdb_id/title/año, se usan directamente para la búsqueda
        (evita extraer título erróneo del nombre de archivo).
        """
        if not self._api_key:
            logger.warning("OPENSUBTITLES_API_KEY no configurada")
            return None

        lang_code = language or "es"
        cache_key = hashlib.md5(file_path.encode()).hexdigest()[:12]
        vtt_path = os.path.join(cache_dir, f"sub_{cache_key}_{lang_code}.vtt")
        if os.path.exists(vtt_path):
            logger.debug("Caché hit OpenSubtitles: %s", vtt_path)
            return vtt_path

        # Usar IMDB ID del catálogo. Es único e invariable: buscar solo por
        # IMDB ID evita descargar subtítulos de una película con título
        # similar pero distinta. Si no hay imdb_id, no se busca (no hay
        # fallback al título: prefiero no descargar a descargar mal).
        if imdb_id:
            subtitle_file_id = self._search_subtitles_by_imdb(imdb_id, lang_code)
        else:
            logger.warning(
                "Sin IMDB ID para %s: no se puede buscar en OpenSubtitles de "
                "forma unívoca. Se omite la descarga.",
                os.path.basename(file_path),
            )
            return None
        if not subtitle_file_id:
            logger.info(
                "Sin resultados en OpenSubtitles para IMDB %s, título %s, año %s, lang %s",
                imdb_id,
                title,
                year,
                lang_code,
            )
            return None

        download_url = self._get_download_url(subtitle_file_id)
        if not download_url:
            logger.warning(
                "No se obtuvo URL de descarga para file_id=%s", subtitle_file_id
            )
            return None

        os.makedirs(cache_dir, exist_ok=True)
        success = self._download_and_convert(download_url, vtt_path)
        if success:
            logger.info("Subtítulo descargado y guardado: %s", vtt_path)
        else:
            logger.error("Fallo al descargar y convertir subtítulo")
        return vtt_path if success else None

    def download_raw_subtitle(
        self,
        file_path: str,
        lang_code: str,
        output_path: str,
        imdb_id: str | None = None,
    ) -> bool:
        """Descarga el subtítulo raw (SRT) desde OpenSubtitles y lo guarda en
        output_path sin convertir a VTT.

        Usa el imdb_id proporcionado para búsqueda unívoca. Si no hay imdb_id,
        intenta extraerlo del nombre de archivo como fallback.
        Devuelve False si la descarga falla (sin clave API, sin IMDB ID, o sin resultados).
        """
        if not self._api_key:
            logger.warning("OPENSUBTITLES_API_KEY no configurada, omitiendo descarga")
            return False

        # Usar el imdb_id proporcionado; si no hay, intentar extraer del nombre
        # de archivo como fallback (patrón legacy).
        if not imdb_id:
            basename = os.path.basename(file_path)
            match = re.search(r"(tt\d+)", basename)
            if match:
                imdb_id = match.group(1)

        if not imdb_id:
            logger.warning(
                f"Sin IMDB ID para {os.path.basename(file_path)}: no se puede "
                "descargar subtítulo raw de OpenSubtitles de forma unívoca."
            )
            return False

        subtitle_file_id = self._search_subtitles_by_imdb(imdb_id, lang_code)
        if not subtitle_file_id:
            logger.warning(
                f"Sin resultados en OpenSubtitles para IMDB {imdb_id}, lang {lang_code}"
            )
            return False

        download_url = self._get_download_url(subtitle_file_id)
        if not download_url:
            logger.warning(
                f"No se obtuvo URL de descarga para file_id={subtitle_file_id}"
            )
            return False

        try:
            resp = requests.get(
                download_url, headers={"User-Agent": _USER_AGENT}, timeout=30
            )
            if resp.status_code != 200:
                logger.warning(
                    f"Error descargando subtítulo raw, status_code={resp.status_code}"
                )
                return False
            raw = resp.content
        except requests.RequestException as e:
            logger.warning(f"Error descargando subtítulo raw: {e}")
            return False

        # Descomprimir gzip si es necesario
        if raw[:2] == b"\x1f\x8b":
            try:
                import gzip

                raw = gzip.decompress(raw)
            except (OSError, EOFError) as e:
                logger.debug("No se pudo descomprimir subtítulo gzip: %s", e)

        # Extraer de ZIP si es necesario
        if raw[:2] == b"PK":
            try:
                import io
                import zipfile

                with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                    names = [
                        n for n in zf.namelist() if n.endswith((".srt", ".vtt", ".ass"))
                    ]
                    if names:
                        raw = zf.read(names[0])
            except (OSError, zipfile.BadZipFile, KeyError, IndexError) as e:
                logger.debug("No se pudo extraer subtítulo de ZIP: %s", e)

        content = raw.decode("utf-8-sig", errors="replace")

        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)
            logger.info("Subtítulo raw guardado: %s", output_path)
            return True
        except OSError as e:
            logger.warning(f"Error guardando subtítulo raw: {e}")
            return False

    # ------------------------------------------------------------------
    # Resolución de metadatos (IMDB ID, título, año)
    # ------------------------------------------------------------------

    def _get_movie_info(
        self, file_path: str
    ) -> tuple[str | None, str | None, int | None]:
        # 1. Resolver vía catálogo local (inyectada por el caller)
        if self._metadata_resolver is not None:
            try:
                imdb_id, title, year = self._metadata_resolver(file_path)
                if imdb_id or title:
                    return imdb_id, title, year
            except Exception as e:  # pragma: no cover - defensa del caller
                logger.warning("metadata_resolver falló para %s: %s", file_path, e)

        # 2. Fallback: extraer título/año del nombre de archivo (patrón legacy)
        title, year = self._extract_info_from_filename(file_path)
        return None, title, year

    def _extract_info_from_filename(
        self, filename: str
    ) -> tuple[str | None, int | None]:
        basename = os.path.basename(filename)
        name_without_ext = os.path.splitext(basename)[0]

        match = re.search(r"-\((\d{4})\)", name_without_ext)
        year = int(match.group(1)) if match else None

        clean_name = re.sub(r"-\(.*$", "", name_without_ext)
        title = clean_name.replace("-", " ").replace(".", " ").upper().strip()

        return title if title else None, year

    # ------------------------------------------------------------------
    # Llamadas a la API de OpenSubtitles
    # ------------------------------------------------------------------

    def _search_subtitles_by_imdb(self, imdb_id: str, lang_code: str) -> int | None:
        """Busca subtítulos en OpenSubtitles exclusivamente por IMDB ID.

        El IMDB ID es único e invariable, por lo que esta búsqueda es la más
        fiable para evitar subtítulos de otra película.
        """
        try:
            mapping = {
                "es": "es-ES,es,spa",
                "en": "en,eng",
            }
            langs = mapping.get(lang_code, lang_code)

            clean_imdb_id = imdb_id
            clean_imdb_id = clean_imdb_id.removeprefix("tt")

            url = f"{_API_BASE}/subtitles?languages={langs}&imdb_id={clean_imdb_id}"

            logger.debug("Request GET OpenSubtitles (por IMDB): %s", url)
            resp = requests.get(url, headers=self._headers, timeout=15)

            if resp.status_code != 200:
                logger.warning(
                    "OpenSubtitles API error %s: %s", resp.status_code, resp.text
                )
                return None

            data = resp.json()
            items = data.get("data", [])
            return self._pick_best(items, lang_code) if items else None
        except Exception as e:
            logger.error("Excepción en _search_subtitles_by_imdb: %s", str(e))
            return None

    def _pick_best(self, items: list, preferred_lang: str = "es") -> int | None:
        def score(item):
            lang = item.get("attributes", {}).get("language", "")
            if preferred_lang == "es":
                lang_score = (
                    0 if lang == "es-ES" else (1 if lang in ("es", "spa") else 2)
                )
            elif preferred_lang == "en":
                lang_score = 0 if lang == "en" else 1
            else:
                lang_score = 0 if lang == preferred_lang else 1
            downloads = item.get("attributes", {}).get("download_count", 0)
            return (lang_score, -downloads)

        items_sorted = sorted(items, key=score)
        best = items_sorted[0]
        files = best.get("attributes", {}).get("files", [])
        if not files:
            return None
        return files[0].get("file_id")

    def _get_download_url(self, file_id: int) -> str | None:
        try:
            url = f"{_API_BASE}/download"
            body = {"file_id": file_id}
            resp = requests.post(url, json=body, headers=self._headers, timeout=15)

            if resp.status_code != 200:
                logger.warning(
                    "OpenSubtitles download error %s: %s", resp.status_code, resp.text
                )
                return None

            data = resp.json()
            link = data.get("link")
            if not link:
                logger.warning(
                    "OpenSubtitles no devolvió link para file_id=%s", file_id
                )
            return link
        except Exception as e:
            logger.error("Excepción en _get_download_url: %s", str(e))
            return None

    def _download_and_convert(self, url: str, vtt_path: str) -> bool:
        try:
            resp = requests.get(url, headers={"User-Agent": _USER_AGENT}, timeout=30)
            if resp.status_code != 200:
                logger.error(
                    "Error descargando subtítulo, status_code=%s", resp.status_code
                )
                return False
            raw = resp.content
        except Exception as e:
            logger.error("Error descargando subtítulo: %s", e)
            return False

        if raw[:2] == b"\x1f\x8b":
            try:
                import gzip

                raw = gzip.decompress(raw)
            except (OSError, EOFError) as e:
                logger.debug("No se pudo descomprimir subtítulo gzip: %s", e)

        if raw[:2] == b"PK":
            try:
                import io
                import zipfile

                with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                    names = [
                        n for n in zf.namelist() if n.endswith((".srt", ".vtt", ".ass"))
                    ]
                    if names:
                        raw = zf.read(names[0])
            except (OSError, zipfile.BadZipFile, KeyError, IndexError) as e:
                logger.debug("No se pudo extraer subtítulo de ZIP: %s", e)

        content = raw.decode("utf-8-sig", errors="replace")

        if not content.strip().startswith("WEBVTT"):
            content = self._srt_to_vtt(content)

        try:
            with open(vtt_path, "w", encoding="utf-8") as f:
                f.write(content)
            logger.info("Subtítulo guardado: %s", vtt_path)
            return True
        except Exception as e:
            logger.error("Error guardando VTT: %s", e)
            return False

    def _srt_to_vtt(self, srt: str) -> str:
        lines = ["WEBVTT", ""]
        for line in srt.splitlines():
            if "-->" in line:
                line = line.replace(",", ".")
            lines.append(line)
        return "\n".join(lines)
