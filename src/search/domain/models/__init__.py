"""Modelos del dominio de búsqueda e indexadores de torrents."""

from dataclasses import dataclass, field

from src.search.domain.language import is_spain_spanish


@dataclass
class SearchResult:
    """Resultado de búsqueda normalizado de un indexador de torrents (Jackett, Prowlarr...)."""

    guid: str
    title: str
    indexer: str
    size: int = 0
    seeders: int = 0
    leechers: int = 0
    magnet_url: str | None = None
    torrent_url: str | None = None
    publish_date: str | None = None
    categories: list[str] = field(default_factory=list)
    source: str = "jackett"
    language: str | None = None

    @property
    def is_spain_spanish(self) -> bool:
        return is_spain_spanish(self.title)

    def to_dict(self) -> dict:
        return {
            "guid": self.guid,
            "title": self.title,
            "indexer": self.indexer,
            "size": self.size,
            "seeders": self.seeders,
            "leechers": self.leechers,
            "magnet_url": self.magnet_url,
            "torrent_url": self.torrent_url,
            "publish_date": self.publish_date,
            "categories": self.categories,
            "source": self.source,
            "language": self.language,
            "is_spain_spanish": self.is_spain_spanish,
        }
