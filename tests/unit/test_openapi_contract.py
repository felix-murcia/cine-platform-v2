"""Hallazgo 96: openapi.json refleja el backend (el CI solo corre con remoto)."""

import json
from pathlib import Path

from server import app

CONTRACT = Path(__file__).resolve().parents[2] / "openapi.json"


def test_openapi_json_esta_al_dia():
    assert json.loads(CONTRACT.read_text(encoding="utf-8")) == json.loads(
        json.dumps(app.openapi())
    ), "Regenera: .venv/bin/python scripts/export_openapi.py"
