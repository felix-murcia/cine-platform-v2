"""Los puertos son contratos exigibles (ADR-024)."""

import importlib
import inspect
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _classes(package: str):
    for path in (ROOT / package).rglob("*.py"):
        parts = path.relative_to(ROOT).with_suffix("").parts
        name = ".".join(parts).removesuffix(".__init__")
        module = importlib.import_module(name)
        yield from (
            value
            for value in vars(module).values()
            if inspect.isclass(value) and value.__module__ == name
        )


def _adapter_classes():
    return (cls for cls in _classes("src") if ".adapters." in cls.__module__)


def _is_port(cls: type) -> bool:
    name = cls.__name__
    return (
        cls.__module__.startswith("src.")
        and ".adapters." not in cls.__module__
        and name[0] == "I"
        and name[1].isupper()
    )


PORTS = [cls for cls in _classes("src") if _is_port(cls)]


def _public_methods(cls: type) -> set[str]:
    return {
        name
        for name, value in vars(cls).items()
        if inspect.isfunction(value) and not name.startswith("_")
    }


def test_los_puertos_declaran_sus_metodos_como_abstractos():
    incomplete = [
        port.__name__
        for port in PORTS
        if not getattr(port, "_is_protocol", False)
        and _public_methods(port) - getattr(port, "__abstractmethods__", frozenset())
    ]
    assert sorted(incomplete) == []


def test_cada_puerto_se_declara_una_sola_vez():
    names = Counter(port.__name__ for port in PORTS)
    assert [name for name, count in names.items() if count > 1] == []


def test_los_adaptadores_implementan_sus_puertos_completos():
    missing = {
        cls.__name__: sorted(cls.__abstractmethods__)
        for cls in _adapter_classes()
        if any(_is_port(base) for base in cls.__mro__[1:])
        and getattr(cls, "__abstractmethods__", None)
    }
    assert missing == {}


def test_los_servicios_inyectados_tienen_puerto():
    expected = {
        "StreamTokenService": "IStreamTokenService",
        "TorrentOptimizerService": "IOptimizationStarter",
    }
    bases = {
        cls.__name__: [base.__name__ for base in cls.__mro__]
        for cls in _classes("src")
        if cls.__name__ in expected
    }
    assert bases.keys() == expected.keys()
    assert all(port in bases[name] for name, port in expected.items()), bases


def test_el_contenedor_no_usa_estado_global_ni_oculta_errores():
    source = (ROOT / "src/bootstrap/container.py").read_text(encoding="utf-8")
    assert "global " not in source
    assert "except " not in source


def test_cada_adaptador_de_subtitulos_implementa_solo_lo_que_sabe_hacer():
    capabilities = {
        "FFmpegSubtitleExtractor": {"get_or_extract", "sync_subtitle"},
        "OpenSubtitlesAdapter": {"get_or_extract", "download_raw_subtitle"},
        "ChainedSubtitleService": {"get_or_extract", "download_raw_subtitle"},
        "AlassSubtitleSyncAdapter": {"sync_subtitle"},
    }
    methods = {"get_or_extract", "download_raw_subtitle", "sync_subtitle"}
    actual = {
        cls.__name__: {name for name in methods if hasattr(cls, name)}
        for cls in _adapter_classes()
        if cls.__name__ in capabilities
    }
    assert actual == capabilities
