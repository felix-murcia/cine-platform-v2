"""A-24: fuera de desarrollo explicito no se arranca sin secretos."""

import subprocess
import sys

import pytest
from src.shared import config

SEGUROS = {
    "SECRET_KEY": "k1",
    "STREAM_SIGNING_KEY": "k2",
    "DATABASE_URL": "postgresql://u:clave@h/db",
    "OAUTH2_CLIENT_SECRET": "k3",
}


@pytest.fixture
def entorno(monkeypatch):
    monkeypatch.setattr(config, "APP_ENV", "production")
    for nombre, valor in SEGUROS.items():
        monkeypatch.setattr(config, nombre, valor)
    return monkeypatch


def test_con_secretos_propios_arranca(entorno):
    config.validate_secrets()


@pytest.mark.parametrize(
    "nombre,valor",
    [
        ("SECRET_KEY", ""),
        ("SECRET_KEY", config.DEFAULT_SECRET_KEY),
        ("STREAM_SIGNING_KEY", ""),
        ("STREAM_SIGNING_KEY", config.DEFAULT_STREAM_SIGNING_KEY),
        ("DATABASE_URL", ""),
        ("DATABASE_URL", "postgresql://cine_user:dev_pass@h/db"),
        ("OAUTH2_CLIENT_SECRET", "dev-client-secret"),
        # Valores publicados en docker-compose.yml.
        ("SECRET_KEY", "dev-secret-key-change-in-production"),
        ("STREAM_SIGNING_KEY", "dev-stream-signing-key-change-in-production"),
        ("OAUTH2_CLIENT_SECRET", "cine-platform-dev-secret"),
    ],
)
@pytest.mark.parametrize("app_env", ["production", "staging", ""])
def test_sin_secreto_no_arranca(entorno, app_env, nombre, valor):
    entorno.setattr(config, "APP_ENV", app_env)
    entorno.setattr(config, nombre, valor)

    with pytest.raises(ValueError, match=nombre):
        config.validate_secrets()


def test_desarrollo_explicito_admite_valores_por_defecto(entorno):
    entorno.setattr(config, "APP_ENV", "development")
    entorno.setattr(config, "SECRET_KEY", config.DEFAULT_SECRET_KEY)

    config.validate_secrets()


def test_sin_variables_se_asume_produccion_sin_debug(tmp_path):
    codigo = (
        "import dotenv; dotenv.load_dotenv = lambda *a, **k: None\n"
        "from src.shared import config\n"
        "print(config.APP_ENV, config.DEBUG)"
    )

    salida = subprocess.run(
        [sys.executable, "-c", codigo],
        env={"PYTHONPATH": str(config.BASE_DIR)},
        capture_output=True,
        text=True,
        check=True,
    )

    assert salida.stdout.split() == ["production", "False"]
