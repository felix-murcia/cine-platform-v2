"""Reglas de descargas fuera del router (H-01, H-02)."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from src.download.adapters.outgoing.category_folders import FilesystemCategoryFolders
from src.download.adapters.outgoing.transmission_client import TransmissionError
from src.download.application.use_cases.list_torrents import ListTorrentsUseCase
from src.download.domain.exceptions import DownloadClientError

TORRENTS = [
    NS(progress=1.0, status="seeding"),
    NS(progress=0.5, status="downloading"),
    NS(progress=0.2, status="stopped"),
]


@pytest.mark.parametrize(
    "status,expected", [("all", [0, 1, 2]), ("completed", [0]), ("active", [1])]
)
def test_filtro_por_estado(status, expected):
    client = Mock()
    client.get_torrents.return_value = TORRENTS

    result = ListTorrentsUseCase(client).execute(status=status)

    assert result == [TORRENTS[i] for i in expected]


def test_el_error_de_transmission_es_del_dominio():
    error = TransmissionError("caído")

    assert isinstance(error, DownloadClientError)
    assert error.message == "caído"


def test_las_categorias_son_las_carpetas(tmp_path):
    (tmp_path / "drama").mkdir()
    (tmp_path / "leeme.txt").write_text("x")

    assert FilesystemCategoryFolders(str(tmp_path)).list_categories() == ["drama"]
    assert FilesystemCategoryFolders(str(tmp_path / "no")).list_categories() == []
