"""Hallazgo 25: el exportador de OpenAPI compone la aplicación real."""

import json
from unittest.mock import patch

from scripts import export_openapi


def test_exporta_el_esquema_de_la_aplicacion(tmp_path):
    salida = tmp_path / "openapi.json"
    with (
        patch.object(export_openapi, "REPO_ROOT", tmp_path),
        patch.object(export_openapi, "OUTPUT", salida),
    ):
        assert export_openapi.main() == 0

    assert "/api/v1/player/progress" in json.loads(salida.read_text())["paths"]
