"""Test de integración: resolución de redirect 301 con torrent_url real de Prowlarr/Jackett.

Obtiene un torrent_url real de Prowlarr o Jackett (si hay credenciales),
verifica que devuelve 301, y comprueba que el adaptador de Transmission resuelve
la redirección y envía metainfo base64 o filename a torrent-add.

Si no hay credenciales ni resultados, se salta con pytest.skip().
"""
import base64
import os

import httpx
import pytest
from unittest.mock import MagicMock, patch

from src.download.adapters.outgoing.transmission_client import TransmissionClientAdapter


def _make_transmission_response() -> MagicMock:
    response = MagicMock()
    response.status_code = 200
    response.headers = {}
    response.json.return_value = {
        "result": "success",
        "arguments": {
            "torrent-added": {"id": 1, "name": "t", "hashString": "h"}
        },
    }
    response.raise_for_status = MagicMock()
    return response


def _obtener_torrent_url_real():
    """Intenta obtener un torrent_url real de Prowlarr o Jackett.

    Retorna (url, fuente) o None si no hay credenciales/resultados.
    """
    # --- Prowlarr ---
    prowlarr_url = os.getenv("PROWLARR_URL", "http://localhost:9696")
    prowlarr_api_key = os.getenv("PROWLARR_API_KEY")
    if prowlarr_api_key:
        try:
            resp = httpx.get(
                f"{prowlarr_url}/api/v1/search",
                params={"query": "matrix", "apikey": prowlarr_api_key},
                timeout=10,
            )
            if resp.status_code == 200:
                for item in resp.json():
                    if item.get("torrent_url"):
                        return item["torrent_url"], "prowlarr"
        except Exception:
            pass

    # --- Jackett ---
    jackett_url = os.getenv("JACKETT_URL", "http://localhost:9117")
    jackett_api_key = os.getenv("JACKETT_API_KEY")
    if jackett_api_key:
        try:
            resp = httpx.get(
                f"{jackett_url}/api/v2.0/indexers/all/results",
                params={"query": "matrix", "apikey": jackett_api_key},
                timeout=10,
            )
            if resp.status_code == 200:
                for item in resp.json().get("results", []):
                    if item.get("torrent_url"):
                        return item["torrent_url"], "jackett"
        except Exception:
            pass

    return None


@pytest.mark.integration
def test_redirect_301_con_torrent_url_real_envia_metainfo_o_filename():
    """Con un torrent_url real que redirija (301), el adaptador debe enviar
    metainfo base64 o filename a Transmission, sin fallar."""
    resultado = _obtener_torrent_url_real()
    if resultado is None:
        pytest.skip(
            "No hay credenciales de Prowlarr/Jackett (PROWLARR_API_KEY / JACKETT_API_KEY) "
            "o no hay resultados con torrent_url. Test de integración omitido."
        )

    torrent_url, fuente = resultado

    # 1. Verificar que el URL real realmente redirige (301/302/307/308)
    resp = httpx.get(
        torrent_url,
        timeout=30,
        follow_redirects=False,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    assert resp.status_code in (301, 302, 307, 308), (
        f"Se esperaba redirect de {fuente} ({torrent_url}), obtuvo {resp.status_code}"
    )

    # 2. Procesar con el adaptador. Transmission mockeado; httpx.get REAL
    #    (petición auténtica a Prowlarr/Jackett para seguir el redirect).
    with patch(
        "src.download.adapters.outgoing.transmission_client.httpx.Client"
    ) as mock_httpx:
        mock_client = MagicMock()
        mock_httpx.return_value = mock_client
        mock_client.post.return_value = _make_transmission_response()

        adapter = TransmissionClientAdapter()
        result = adapter.add_torrent(torrent_url, category="Películas")

    # 3. Verificar que se llamó a Transmission con filename o metainfo
    payload = mock_client.post.call_args.kwargs["json"]
    assert payload["method"] == "torrent-add"
    args = payload["arguments"]
    assert "filename" in args or "metainfo" in args, (
        f"Se esperaba filename o metainfo en el payload, obtuvo: {list(args.keys())}"
    )
    assert result["id"] == 1
