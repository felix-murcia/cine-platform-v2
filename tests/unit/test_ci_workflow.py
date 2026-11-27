"""El workflow de CI declara variables de entorno con la clave que Actions lee."""

import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/ci.yml"


def test_las_variables_del_job_se_declaran_con_env():
    texto = WORKFLOW.read_text()

    assert not re.search(r"^ +environment:", texto, re.MULTILINE)
    assert re.search(r"^    env:\n      DATABASE_URL:", texto, re.MULTILINE)
