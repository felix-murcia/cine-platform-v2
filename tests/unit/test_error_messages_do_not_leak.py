"""Hallazgo 68: los mensajes que llegan al cliente no llevan URL ni claves."""

from unittest.mock import Mock, patch

import pytest
from src.download.adapters.outgoing import torrent_source
from src.download.adapters.outgoing.transmission_client import TransmissionClientAdapter
from src.download.domain.exceptions import DownloadClientError
from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter
from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter
from src.search.domain.errors import IndexerUnavailableError

SECRET = "http://interno:9117/dl?apikey=clave-secreta"


@pytest.mark.parametrize(
    "client_class", [JackettIndexerAdapter, ProwlarrIndexerAdapter]
)
def test_un_indexador_caido_no_publica_la_url(client_class):
    client = client_class(base_url="http://indexer", api_key="clave-secreta")
    client._client = Mock(get=Mock(side_effect=OSError(SECRET)))

    with pytest.raises(IndexerUnavailableError) as error:
        client.search("matrix")

    assert "secreta" not in str(error.value)
    assert "interno" not in str(error.value)


def test_un_fallo_al_resolver_el_torrent_no_publica_la_url():
    with (
        patch.object(torrent_source.httpx, "get", side_effect=OSError(SECRET)),
        pytest.raises(DownloadClientError) as error,
    ):
        TransmissionClientAdapter._source_arguments(SECRET)

    assert "secreta" not in error.value.message


def test_un_403_del_indexador_no_publica_la_url():
    with (
        patch.object(torrent_source.httpx, "get", return_value=Mock(status_code=403)),
        pytest.raises(DownloadClientError) as error,
    ):
        TransmissionClientAdapter._source_arguments(SECRET)

    assert "secreta" not in error.value.message
    assert "autenticación" in error.value.message
