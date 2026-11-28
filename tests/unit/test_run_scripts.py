"""run_dev.sh arranca desarrollo y run_prod.sh arranca producción."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _texto(nombre: str) -> str:
    return (ROOT / nombre).read_text()


def _servicios(nombre: str) -> list[str]:
    bloque = _texto(nombre).split("\nservices:\n", 1)[1].split("\nnetworks:\n", 1)[0]
    return re.findall(r"^  ([\w-]+):$", bloque, re.MULTILINE)


def test_run_prod_usa_la_configuracion_de_produccion():
    script = _texto("run_prod.sh")

    assert "docker-compose.prod.yml" in script
    assert ".env.prod" in script
    assert ".env.dev" not in script


def test_compose_de_produccion_no_contiene_ajustes_de_desarrollo():
    texto = _texto("docker-compose.prod.yml")

    assert "APP_ENV=production" in texto
    assert "target: prod" in texto
    assert "frontend-dev" not in _servicios("docker-compose.prod.yml")
    for publicado in ("change-in-production", "dev_pass", "dev-secret", ".env.dev"):
        assert publicado not in texto


def test_produccion_reutiliza_el_volumen_de_postgres():
    texto = _texto("docker-compose.prod.yml")

    assert "\nname: cine-platform-v2\n" in texto
    assert "postgres-data:/var/lib/postgresql/data" in texto


def test_ningun_script_borra_volumenes():
    prohibido = re.compile(
        r"\s(-[a-zA-Z]*[vV][a-zA-Z]*|--volumes|--renew-anon-volumes)(\s|$)"
        r"|docker\s+(volume|system)\s+(rm|prune)"
    )
    for guion in [*ROOT.glob("*.sh"), *ROOT.glob("scripts/*.sh")]:
        for linea in guion.read_text().splitlines():
            if "docker" in linea or "compose" in linea:
                assert not prohibido.search(linea), f"{guion.name}: {linea}"


def test_el_frontend_de_produccion_solo_se_define_en_su_compose():
    assert "frontend" not in _servicios("docker-compose.yml")


def test_el_arranque_e2e_se_detiene_si_falla_un_comando_canalizado():
    script = _texto("scripts/start_e2e.sh")

    # Sin pipefail, `seed ... | tail` oculta el fallo del seed.
    assert script.index("\nset -eo pipefail\n") < script.index("| tail")
