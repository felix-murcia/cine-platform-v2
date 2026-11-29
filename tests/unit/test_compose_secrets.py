"""Hallazgo 93: los compose no llevan secretos; salen de los ficheros de entorno."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ASSIGNMENT = re.compile(
    r"^\s*(?:- )?([A-Z_0-9]*(?:SECRET|PASSWORD|SECRET_KEY|SIGNING_KEY|API_KEY|TOKEN))"
    r"(?:=|:\s*)(\S.*)$",
    re.MULTILINE,
)
# Solo referencias: ${X}, ${X:?} o ${X:-} sin valor por defecto.
REFERENCE = re.compile(r"\$\{[A-Z_0-9]+(?::\?[^}]*|:-)?\}")


@pytest.mark.parametrize("name", ["docker-compose.yml", "docker-compose.prod.yml"])
def test_el_compose_no_fija_secretos(name):
    literals = [
        variable
        for variable, value in ASSIGNMENT.findall((ROOT / name).read_text())
        if not REFERENCE.fullmatch(value.strip().strip('"'))
    ]

    assert literals == []
