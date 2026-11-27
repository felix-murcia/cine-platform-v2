"""Adaptador de salida Transmission - cliente RPC síncrono sobre httpx.

Implementa el puerto ITorrentClient. Las dependencias apuntan al dominio:
este adaptador no es conocido por el dominio.
"""

import base64
import logging
from typing import Any, ClassVar

import httpx

logger = logging.getLogger(__name__)

from src.download.domain.exceptions import DownloadClientError
from src.download.domain.models import Torrent
from src.download.domain.ports.out import ITorrentClient
from src.shared.config import TRANSMISSION_PASS, TRANSMISSION_URL, TRANSMISSION_USER


class TransmissionError(DownloadClientError):
    """Error devuelto por Transmission RPC."""


class TransmissionClientAdapter(ITorrentClient):
    """Adaptador saliente que implementa ITorrentClient sobre Transmission RPC."""

    # Códigos de estado de Transmission RPC -> strings del dominio.
    # 0 stopped, 1 check_wait, 2 checking, 3 download_wait,
    # 4 downloading, 5 seed_wait, 6 seeding
    _TRANSMISSION_STATUS: ClassVar[dict[int, str]] = {
        0: "stopped",
        1: "check_wait",
        2: "checking",
        3: "download_wait",
        4: "downloading",
        5: "seed_wait",
        6: "seeding",
    }

    def __init__(
        self,
        url: str | None = None,
        username: str | None = None,
        password: str | None = None,
        timeout: int = 30,
    ):
        # username no se usa en v2 (v2 no usa usuario de Transmission)
        self._url = url or TRANSMISSION_URL
        self._username = username or TRANSMISSION_USER
        self._password = password or TRANSMISSION_PASS
        self._timeout = timeout
        self._session_id: str | None = None
        self._client = httpx.Client(
            base_url=self._url,
            headers={"Content-Type": "application/json"},
            timeout=timeout,
        )

    # --- ITorrentClient ---------------------------------------------------

    def add_torrent(
        self,
        source: str,
        category: str | None = None,
        download_dir: str | None = None,
        paused: bool = False,
    ) -> dict:
        """
        Añade un torrent o magnet a la cola de descargas.

        Estrategia (replica del legacy, mejorada):
        - magnet: prioridad absoluta, se envía como `filename` directamente.
        - URL http/https: no se siguen redirecciones automáticamente. Se hace
          `allow_redirects=False` y se lee `Location`:
            * si apunta a magnet: -> se usa como `filename`.
            * si apunta a URL HTTP: se descarga el .torrent y se envía como
              `metainfo` codificado en base64.
          403 -> TransmissionError con mensaje de autenticación.
        - Cualquier otro valor: se asume metainfo base64 o path local.
        """
        source = source.strip()
        arguments: dict[str, Any] = {
            "download-dir": download_dir,
            "paused": paused,
        }

        if source.startswith("magnet:"):
            # Prioridad magnet: enviar directamente como filename.
            arguments["filename"] = source
        elif source.startswith("http"):
            # Resolución manual de redirecciones (allow_redirects=False).
            # Prowlarr/Jackett redirigen (301) a magnet: cuando tienen el hash,
            # y a la URL del sitio cuando solo tienen el .torrent.
            try:
                response = httpx.get(
                    source,
                    timeout=30,
                    follow_redirects=False,
                    headers={"User-Agent": "Mozilla/5.0"},
                )

                if response.status_code in (301, 302, 307, 308):
                    final_url = response.headers.get("Location", "")
                    if final_url.startswith("magnet:"):
                        # Redirect a magnet: usar como filename.
                        arguments["filename"] = final_url
                    elif final_url.startswith("http"):
                        # Redirect a URL del sitio: descargar .torrent y enviar
                        # como metainfo base64.
                        r2 = httpx.get(
                            final_url,
                            timeout=30,
                            headers={"User-Agent": "Mozilla/5.0"},
                        )
                        if r2.status_code == 403:
                            raise TransmissionError(
                                "El sitio requiere autenticación para descargar "
                                f"el .torrent ({final_url[:60]}). Usa un enlace "
                                "magnet o configura las credenciales del "
                                "indexador en Prowlarr/Jackett."
                            )
                        r2.raise_for_status()
                        arguments["metainfo"] = base64.b64encode(r2.content).decode(
                            "utf-8"
                        )
                    else:
                        # Redirect sin Location útil: pasar URL original.
                        arguments["filename"] = source
                elif response.status_code == 200:
                    if str(response.url).startswith("magnet:"):
                        arguments["filename"] = str(response.url)
                    else:
                        arguments["metainfo"] = base64.b64encode(
                            response.content
                        ).decode("utf-8")
                elif response.status_code == 403:
                    raise TransmissionError(
                        "El sitio requiere autenticación para descargar "
                        f"el .torrent ({source[:60]}). Usa un enlace magnet o "
                        "configura las credenciales del indexador en "
                        "Prowlarr/Jackett."
                    )
                else:
                    response.raise_for_status()
                    arguments["metainfo"] = base64.b64encode(response.content).decode(
                        "utf-8"
                    )
            except TransmissionError:
                raise
            except Exception as exc:
                raise TransmissionError(f"Error al procesar URL del torrent: {exc!s}")
        else:
            # Metainfo base64 o path local.
            arguments["metainfo"] = source

        if category:
            arguments["labels"] = [category]

        result = self._make_request("torrent-add", arguments)
        added = result.get("torrent-added") or result.get("torrent-duplicate", {})
        return {
            "id": added.get("id"),
            "name": added.get("name"),
            "hash": added.get("hashString"),
            "category": category,
            "download_dir": download_dir,
        }

    def get_torrents(self, ids: list[int] | None = None) -> list[Torrent]:
        fields = [
            "id",
            "name",
            "hashString",
            "status",
            "progress",
            "sizeWhenDone",
            "downloadedEver",
            "uploadRatio",
            "rateUpload",
            "rateDownload",
            "eta",
            "addedDate",
            "doneDate",
            "magnetLink",
            "files",
            "labels",
            "downloadDir",
        ]
        args: dict[str, Any] = {"fields": fields}
        if ids:
            args["ids"] = ids
        result = self._make_request("torrent-get", args)
        torrents: list[Torrent] = []
        for item in result.get("torrents", []):
            labels = item.get("labels") or []
            torrents.append(
                Torrent(
                    id=item.get("id"),
                    name=item.get("name"),
                    hash_string=item.get("hashString"),
                    status=self._TRANSMISSION_STATUS.get(
                        item.get("status"), str(item.get("status", ""))
                    ),
                    progress=item.get("progress"),
                    size_when_done=item.get("sizeWhenDone"),
                    downloaded_ever=item.get("downloadedEver"),
                    upload_ratio=item.get("uploadRatio"),
                    rate_upload=item.get("rateUpload"),
                    rate_download=item.get("rateDownload"),
                    eta=item.get("eta"),
                    added_date=item.get("addedDate"),
                    done_date=item.get("doneDate"),
                    magnet_link=item.get("magnetLink"),
                    files=item.get("files") or [],
                    category=labels[0] if labels else None,
                    download_dir=item.get("downloadDir"),
                )
            )
        return torrents

    def get_torrent(self, torrent_id: int) -> Torrent | None:
        torrents = self.get_torrents(ids=[torrent_id])
        return torrents[0] if torrents else None

    def _normalize_name(self, name: str) -> str:
        """Normaliza un nombre para comparación: lowercase, quita espacios, puntos, paréntesis, corchetes, guiones."""
        import re

        if not name:
            return ""
        # Quitar extensión si la tiene
        name = re.sub(r"\.(mkv|mp4|avi|mov|webm|m4v)$", "", name, flags=re.IGNORECASE)
        # Remover caracteres especiales y convertir a lowercase
        normalized = re.sub(r"[^a-z0-9]", "", name.lower())
        return normalized

    def get_torrent_file_path(
        self, torrent_id: int, filename: str | None = None
    ) -> str | None:
        """
        Obtiene la ruta completa del archivo de video de un torrent.

        IMPORTANTE: Esta función IGNORA el downloadDir de Transmission y busca
        ÚNICAMENTE en las rutas correctas configuradas en TORRENT_SEARCH_PATHS.

        Args:
            torrent_id: ID del torrent
            filename: Nombre del archivo específico (opcional)

        Returns:
            Ruta completa al archivo o None si no se encuentra
        """
        import os

        logger.info(
            "[TransmissionClientAdapter] get_torrent_file_path: torrent_id=%s, filename=%s",
            torrent_id,
            filename,
        )

        torrent = self.get_torrent(torrent_id)
        if not torrent:
            logger.warning(
                "[TransmissionClientAdapter] get_torrent_file_path: torrent %s no encontrado en Transmission",
                torrent_id,
            )
            return None

        if not filename:
            filename = torrent.name

        logger.info(
            "[TransmissionClientAdapter] get_torrent_file_path: buscar archivo '%s' para torrent %s (download_dir=%s)",
            filename,
            torrent_id,
            torrent.download_dir,
        )

        search_paths = [
            "/downloads/",
            "/downloads/complete/",
            "/downloads/incomplete/",
        ]

        filename_norm = self._normalize_name(filename)

        # Búsqueda directa: archivo con el nombre exacto
        for base in search_paths:
            candidate = os.path.join(base, filename)
            if os.path.isfile(candidate):
                logger.info(
                    "[TransmissionClientAdapter] Archivo encontrado (búsqueda directa): %s",
                    candidate,
                )
                return candidate

        # Búsqueda con extensiones comunes
        common_extensions = [".mkv", ".mp4", ".avi", ".mov", ".webm", ".m4v"]
        for base in search_paths:
            for ext in common_extensions:
                if filename.lower().endswith(ext):
                    continue
                candidate = os.path.join(base, filename + ext)
                if os.path.isfile(candidate):
                    logger.info(
                        "[TransmissionClientAdapter] Archivo encontrado (con extensión): %s",
                        candidate,
                    )
                    return candidate

        # Búsqueda en subdirectorios: cuando filename es un directorio (torrent con múltiples archivos)
        for base in search_paths:
            if not os.path.exists(base):
                logger.warning(
                    "[TransmissionClientAdapter] Ruta base no existe: %s",
                    base,
                )
                continue
            try:
                items = os.listdir(base)
                logger.info(
                    "[TransmissionClientAdapter] Contenido de %s: %s",
                    base,
                    items[:10],
                )
                for item in items:
                    item_path = os.path.join(base, item)
                    if os.path.isdir(item_path):
                        item_norm = self._normalize_name(item)
                        # Coincidir si el nombre normalizado del directorio contiene el filename normalizado
                        # o viceversa (maneja casos como "The Matrix (1999)" vs "thematrix1999")
                        dir_matches = (
                            filename_norm
                            and item_norm
                            and (
                                filename_norm in item_norm or item_norm in filename_norm
                            )
                        )
                        if dir_matches:
                            try:
                                sub_files = os.listdir(item_path)
                                video_files = [
                                    f
                                    for f in sub_files
                                    if f.lower().endswith(
                                        (
                                            ".mkv",
                                            ".mp4",
                                            ".avi",
                                            ".mov",
                                            ".webm",
                                            ".m4v",
                                        )
                                    )
                                ]
                                if video_files:
                                    # Devolver el archivo de video más grande
                                    def _size(f, path=item_path):
                                        try:
                                            return os.path.getsize(
                                                os.path.join(path, f)
                                            )
                                        except OSError:
                                            return 0

                                    video_files.sort(key=_size, reverse=True)
                                    found = os.path.join(item_path, video_files[0])
                                    logger.info(
                                        "[TransmissionClientAdapter] Archivo encontrado (subdirectorio coincidente): %s (directorio='%s', archivo='%s')",
                                        found,
                                        item,
                                        video_files[0],
                                    )
                                    return found
                            except Exception as e:
                                logger.warning(
                                    "[TransmissionClientAdapter] Error listando subdirectorio %s: %s",
                                    item_path,
                                    e,
                                )
                        # También búsqueda legacy: filename contenido en nombre de archivo
                        try:
                            sub_files = os.listdir(item_path)
                            for file in sub_files:
                                if (
                                    filename.lower() in file.lower()
                                    and file.lower().endswith(
                                        (
                                            ".mkv",
                                            ".mp4",
                                            ".avi",
                                            ".mov",
                                            ".webm",
                                            ".m4v",
                                        )
                                    )
                                ):
                                    found = os.path.join(item_path, file)
                                    logger.info(
                                        "[TransmissionClientAdapter] Archivo encontrado (subdirectorio legacy): %s",
                                        found,
                                    )
                                    return found
                        except Exception as e:
                            logger.warning(
                                "[TransmissionClientAdapter] Error listando subdirectorio %s (legacy): %s",
                                item_path,
                                e,
                            )
            except Exception as e:
                logger.warning(
                    "[TransmissionClientAdapter] Error listando %s: %s",
                    base,
                    e,
                )

        logger.warning(
            "[TransmissionClientAdapter] Archivo '%s' no encontrado en ninguna ruta de búsqueda: %s",
            filename,
            search_paths,
        )
        return None

        return None

    def remove_torrent(self, torrent_id: int, delete_files: bool = False) -> bool:
        try:
            self._make_request(
                "torrent-remove",
                {"ids": [torrent_id], "delete-local-data": delete_files},
            )
        except TransmissionError as exc:
            if exc.status_code == 404 or "not found" in str(exc).lower():
                return True
            raise
        return True

    def stop_torrent(self, torrent_id: int) -> bool:
        self._make_request("torrent-stop", {"ids": [torrent_id]})
        return True

    def start_torrent(self, torrent_id: int) -> bool:
        self._make_request("torrent-start", {"ids": [torrent_id]})
        return True

    # --- helpers de RPC ---------------------------------------------------

    def _make_request(
        self, method: str, arguments: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        payload = {"method": method, "arguments": arguments or {}}
        if self._session_id is None:
            self._get_session_id()
        headers = (
            {"X-Transmission-Session-Id": self._session_id} if self._session_id else {}
        )
        response = self._client.post("/transmission/rpc", json=payload, headers=headers)
        if response.status_code == 409:
            self._session_id = None
            self._get_session_id()
            headers = (
                {"X-Transmission-Session-Id": self._session_id}
                if self._session_id
                else {}
            )
            response = self._client.post(
                "/transmission/rpc", json=payload, headers=headers
            )
        response.raise_for_status()
        data = response.json()
        if data.get("result") != "success":
            message = data.get("arguments", {}).get("message", str(data))
            raise TransmissionError(message, status_code=response.status_code)
        return data.get("arguments", {})

    def _get_session_id(self) -> None:
        response = self._client.post(
            "/transmission/rpc", json={"method": "session-get"}
        )
        if response.status_code == 409:
            session_id = response.headers.get("X-Transmission-Session-Id")
            if session_id:
                self._session_id = session_id
                self._client.post(
                    "/rpc",
                    json={"method": "session-get"},
                    headers={"X-Transmission-Session-Id": session_id},
                )
