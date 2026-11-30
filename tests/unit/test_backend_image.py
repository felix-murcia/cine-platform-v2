"""La imagen del backend lleva los scripts de mantenimiento (hallazgo 100)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOLO_DESARROLLO = {"scripts/seed_e2e.py", "scripts/start_e2e.sh", "scripts/stop_e2e.sh"}


def test_la_imagen_incluye_los_scripts_de_mantenimiento():
    dockerfile = (ROOT / "Dockerfile.backend").read_text()
    ignorados = set((ROOT / ".dockerignore").read_text().split())

    assert "COPY scripts/ /app/scripts/" in dockerfile
    assert "scripts" not in ignorados
    assert SOLO_DESARROLLO <= ignorados
