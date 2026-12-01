"""Hallazgo 152: los subtítulos sincronizados sobreviven a los despliegues."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_la_cache_de_subtitulos_esta_en_un_directorio_del_servidor():
    compose = (ROOT / "docker-compose.prod.yml").read_text()
    cache = re.search(r"- SUBTITLE_CACHE_DIR=(\S+)", compose)

    assert cache
    assert re.search(rf"- /\S+:{re.escape(cache.group(1))}:rw", compose)
