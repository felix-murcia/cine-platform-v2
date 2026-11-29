"""El workflow de CI declara variables de entorno con la clave que Actions lee."""

import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/ci.yml"


def test_las_variables_del_job_se_declaran_con_env():
    texto = WORKFLOW.read_text()

    assert not re.search(r"^ +environment:", texto, re.MULTILINE)
    assert re.search(r"^    env:\n      DATABASE_URL:", texto, re.MULTILINE)


def test_el_job_e2e_arranca_los_servicios_antes_de_probar():
    job = WORKFLOW.read_text().split("\n  e2e-tests:\n")[1]
    pasos = [
        "playwright install --with-deps chromium firefox",
        "./scripts/start_e2e.sh",
        "npm run test:e2e",
    ]

    posiciones = [job.find(paso) for paso in pasos]

    assert -1 not in posiciones
    assert posiciones == sorted(posiciones)


def test_el_arranque_e2e_apunta_el_frontend_al_backend_local():
    script = (WORKFLOW.parents[2] / "scripts/start_e2e.sh").read_text()

    variable = 'export BACKEND_URL="http://localhost:$E2E_BACKEND_PORT"'

    assert -1 < script.find(variable) < script.find("npm run dev")
