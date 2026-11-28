"""Hallazgo 74: los servicios de desarrollo vuelven tras reiniciar el equipo."""

import re
from pathlib import Path

import pytest

COMPOSE = (Path(__file__).resolve().parents[2] / "docker-compose.yml").read_text()


@pytest.mark.parametrize("service", ["postgres", "redis", "backend", "frontend-dev"])
def test_el_servicio_se_reinicia(service):
    # El bloque de un servicio acaba en la siguiente línea con menos sangría.
    block = re.search(rf"(?m)^  {service}:\n((?:    .*\n|\s*\n|  #.*\n)+)", COMPOSE)

    assert block and "\n    restart: unless-stopped\n" in "\n" + block.group(1)
