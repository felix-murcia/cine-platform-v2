"""Adaptador de salida Transmission - cliente RPC síncrono sobre httpx.

Implementa el puerto ITorrentClient. Las dependencias apuntan al dominio:
este adaptador no es conocido por el dominio.
"""

import logging
from typing import Any, ClassVar

import httpx
from src.download.adapters.outgoing.downloaded_video_locator import (
    locate_video,
)
from src.download.adapters.outgoing.torrent_source import (
    TorrentSourceError,
    source_arguments,
)
from src.download.domain.exceptions import DownloadClientError
from src.download.domain.models import Torrent
from src.download.domain.ports.out import ITorrentClient
from src.shared.config import TRANSMISSION_PASS, TRANSMISSION_URL, TRANSMISSION_USER

logger = logging.getLogger(__name__)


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

    SEARCH_PATHS: ClassVar[tuple[str, ...]] = (
        "/downloads/",
        "/downloads/complete/",
        "/downloads/incomplete/",
    )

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
            # Sin URL, _make_request avisa antes de usar el cliente.
            base_url=self._url or "",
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
        """Añade un torrent, magnet o URL a la cola de descargas."""
        arguments: dict[str, Any] = {
            "download-dir": download_dir,
            "paused": paused,
            **self._source_arguments(source.strip()),
        }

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

    @staticmethod
    def _source_arguments(source: str) -> dict[str, str]:
        try:
            return source_arguments(source)
        except TorrentSourceError as exc:
            raise TransmissionError(str(exc)) from exc
        except Exception as exc:
            logger.warning("No se pudo resolver el torrent: %s", type(exc).__name__)
            raise TransmissionError("Error al procesar URL del torrent") from exc

    def get_torrent_file_path(
        self, torrent_id: int, filename: str | None = None
    ) -> str | None:
        """Ruta del vídeo de un torrent, o None si no está en disco.

        Ignora el downloadDir de Transmission y busca solo en SEARCH_PATHS.
        """
        torrent = self.get_torrent(torrent_id)
        if not torrent:
            logger.warning("Torrent %s no encontrado en Transmission", torrent_id)
            return None

        filename = filename or torrent.name
        found = locate_video(
            filename,
            self._normalize_name(filename),
            self.SEARCH_PATHS,
            self._normalize_name,
        )
        if found:
            logger.info("Archivo del torrent %s: %s", torrent_id, found)
        else:
            logger.warning(
                "Archivo '%s' no encontrado en %s", filename, self.SEARCH_PATHS
            )
        return found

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
        if not self._url:
            raise TransmissionError("falta TRANSMISSION_URL")
        try:
            return self._call_rpc(method, arguments)
        except httpx.HTTPError as exc:
            # El mensaje de httpx incluye la URL: no sale del adaptador.
            logger.warning("Fallo RPC de Transmission: %s", type(exc).__name__)
            raise TransmissionError("sin respuesta") from exc

    def _call_rpc(
        self, method: str, arguments: dict[str, Any] | None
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
