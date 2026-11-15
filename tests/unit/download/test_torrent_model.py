"""Tests del modelo de dominio Torrent."""

import pytest

from src.download.domain.models import Torrent


class TestTorrentToDict:
    """to_dict() debe serializar sin fallar aunque Transmission devuelva
    campos nulos (p. ej. progress=None para un torrent parado)."""

    def test_to_dict_con_progreso_none_no_lanza_typeerror(self):
        """Transmission devuelve progress=null en torrents parados/colados;
        to_dict() debe normalizarlo a 0.0 en lugar de lanzar TypeError."""
        t = Torrent(
            id=1,
            name="The Matrix (1999) [1080p]",
            hash_string="d7a46713eaee18c746b3254b7d1492a50fd9d6ce",
            status="stopped",
            progress=None,
            size_when_done=1932735104,
            downloaded_ever=0,
            upload_ratio=0.0,
            rate_upload=0,
            rate_download=0,
            eta=0,
            added_date=1000,
            done_date=None,
            magnet_link=None,
            files=[],
            category="Películas",
            download_dir="/downloads/complete",
        )

        data = t.to_dict()

        assert data["progress"] == 0.0
        assert data["status"] == "stopped"
        assert data["category"] == "Películas"

    @pytest.mark.parametrize("progress", [0.0, 0.5, 1.0])
    def test_to_dict_con_progreso_valor_numerico(self, progress: float):
        """Con progreso numerico se multiplica por 100 y se redondea a 1 decimal."""
        t = Torrent(id=1, name="t", hash_string="h", progress=progress)
        assert t.to_dict()["progress"] == round(progress * 100, 1)

    def test_to_dict_calcula_progreso_desde_tamano_cuando_progreso_none(self):
        """Si Transmission devuelve progress=None (torrent parado/seeding),
        to_dict lo calcula como downloadedEver / sizeWhenDone.
        Matrix: 1992277407 / 1992277407 = 1.0 -> 100%."""
        t = Torrent(
            id=2,
            name="The Matrix (1999) [1080p]",
            hash_string="d7a46713eaee18c746b3254b7d1492a50fd9d6ce",
            status="seeding",
            progress=None,
            size_when_done=1992277407,
            downloaded_ever=1992277407,
            upload_ratio=0.0,
            rate_upload=0,
            rate_download=0,
            eta=-1,
            added_date=1000,
            done_date=2000,
            magnet_link=None,
            files=[],
            category="Películas",
            download_dir="/downloads/complete",
        )

        assert t.to_dict()["progress"] == 100.0

    def test_to_dict_progreso_none_sin_tamano_devuelve_cero(self):
        """progress=None y sin size_when_done -> 0.0 (evita division por cero)."""
        t = Torrent(id=1, name="t", hash_string="h", progress=None, size_when_done=0, downloaded_ever=0)
        assert t.to_dict()["progress"] == 0.0
