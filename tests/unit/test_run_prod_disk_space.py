"""Hallazgo 154: un despliegue no debe llenar el disco de Docker."""

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _desplegar(tmp_path: Path, libres_gb: int):
    registro = tmp_path / "docker.log"
    guiones = {
        "bin/docker": f'echo "$*" >> {registro}\n'
        f'if [ "$1" = info ]; then echo {tmp_path}; fi',
        "bin/df": f'printf "Avail\\n {libres_gb}G\\n"',
        "scripts/ensure_prod_db_role.sh": "true",
    }
    for nombre, cuerpo in guiones.items():
        guion = tmp_path / nombre
        guion.parent.mkdir(exist_ok=True)
        guion.write_text(f"#!/usr/bin/env bash\n{cuerpo}\n")
        guion.chmod(0o755)
    shutil.copy(ROOT / "run_prod.sh", tmp_path)
    resultado = subprocess.run(
        ["bash", str(tmp_path / "run_prod.sh")],
        env={"PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin"},
        capture_output=True,
        text=True,
    )
    return resultado, registro.read_text().splitlines()


def test_sin_espacio_suficiente_no_construye(tmp_path):
    resultado, llamadas = _desplegar(tmp_path, libres_gb=9)

    assert resultado.returncode != 0
    assert "Espacio insuficiente" in resultado.stderr
    assert not [c for c in llamadas if " build" in c or " up " in c]


def test_con_espacio_despliega_y_limpia_las_imagenes_sin_etiqueta(tmp_path):
    resultado, llamadas = _desplegar(tmp_path, libres_gb=10)

    assert resultado.returncode == 0, resultado.stderr
    assert [c for c in llamadas if c.endswith(" build")]
    assert llamadas[-1] == "image prune -f"
