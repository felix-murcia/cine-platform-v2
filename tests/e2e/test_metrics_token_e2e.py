"""/metrics solo responde con el token configurado."""

import pytest
from src.shared import config


@pytest.mark.parametrize(
    "token,cabeceras",
    [
        ("", {}),
        ("", {"authorization": "Bearer "}),
        ("secreto", {}),
        ("secreto", {"authorization": "Bearer otro"}),
    ],
)
def test_sin_token_valido_no_existe(client, monkeypatch, token, cabeceras):
    monkeypatch.setattr(config, "METRICS_TOKEN", token)

    assert client.get("/metrics", headers=cabeceras).status_code == 404


def test_con_token_valido_devuelve_metricas(client, monkeypatch):
    monkeypatch.setattr(config, "METRICS_TOKEN", "secreto")

    response = client.get("/metrics", headers={"authorization": "Bearer secreto"})

    assert response.status_code == 200
    assert "http_requests_total" in response.text
