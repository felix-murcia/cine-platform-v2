"""Modelos del dominio de descargas."""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class OptimizationTrace:
    """Rastro en BD de una optimización asociada a una descarga.

    El rastro pertenece a la descarga, no a la película: la copia optimizada
    vive en la biblioteca y es intocable.
    """

    id: str
    status: str
    torrent_id: Optional[str] = None
    filename: Optional[str] = None


@dataclass
class Torrent:
    """Entidad que representa una descarga de torrent de Transmission."""

    id: Optional[int] = None
    name: str = ""
    hash_string: str = ""
    status: str = ""
    progress: float = 0.0
    size_when_done: int = 0
    downloaded_ever: int = 0
    upload_ratio: float = 0.0
    rate_upload: int = 0
    rate_download: int = 0
    eta: int = -1
    added_date: int = 0
    done_date: Optional[int] = None
    magnet_link: Optional[str] = None
    files: List[dict] = field(default_factory=list)
    category: Optional[str] = None
    download_dir: Optional[str] = None

    def to_dict(self) -> dict:
        # Transmission reporta progress=None en torrents parados/seeding.
        # Calculamos desde downloaded_ever / size_when_done para reflejar el
        # progreso real (coincide con el comportamiento de legacy).
        progress = self.progress
        if progress is None and self.size_when_done:
            progress = self.downloaded_ever / self.size_when_done
        progress = progress or 0.0

        return {
            "id": self.id,
            "name": self.name,
            "hash": self.hash_string,
            "status": self.status,
            "progress": round(progress * 100, 1),
            "size_total": self.size_when_done,
            "size_downloaded": self.downloaded_ever,
            "upload_ratio": round(self.upload_ratio, 2),
            "rate_upload": self.rate_upload,
            "rate_download": self.rate_download,
            "eta": self.eta,
            "added_date": self.added_date,
            "done_date": self.done_date,
            "magnet_link": self.magnet_link,
            "files": self.files,
            "category": self.category,
            "download_dir": self.download_dir,
        }
