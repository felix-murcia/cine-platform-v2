"""Migraciones de la Fase 3 sobre una base propia con datos previos."""

import os
import subprocess
import sys
from unittest.mock import patch

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError
from src.proposals.adapters.persistence.proposal_model import ProposalModel
from tests.conftest import _TEST_DATABASE_URL, _assert_safe_test_database

_BASE = "cine_migraciones_test"


def _alembic(url, *args, check=True):
    entorno = {"DATABASE_URL": url, "APP_ENV": "development"}
    resultado = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        # faulthandler: un SIGSEGV deja la traza de Python en stderr (hallazgo 81).
        env=os.environ | entorno | {"PYTHONFAULTHANDLER": "1"},
        check=False,
        capture_output=True,
        text=True,
    )
    if check:
        assert resultado.returncode == 0, (
            f"alembic {args} terminó con {resultado.returncode}:\n{resultado.stderr}"
        )
    return resultado


@pytest.fixture
def base_vacia():
    url = sa.engine.make_url(_assert_safe_test_database(_TEST_DATABASE_URL))
    admin = sa.create_engine(url, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.exec_driver_sql(f"DROP DATABASE IF EXISTS {_BASE}")
        conn.exec_driver_sql(f"CREATE DATABASE {_BASE}")
    destino = url.set(database=_BASE).render_as_string(hide_password=False)
    engine = sa.create_engine(destino)
    yield destino, engine
    engine.dispose()
    with admin.connect() as conn:
        conn.exec_driver_sql(f"DROP DATABASE {_BASE}")
    admin.dispose()


def _sql(engine, sentencia):
    with engine.begin() as conn:
        resultado = conn.exec_driver_sql(sentencia)
        return resultado.fetchall() if resultado.returns_rows else None


def _usuario(engine, uid, oauth_id="NULL"):
    _sql(
        engine,
        "INSERT INTO users (id, email, username, oauth_provider, oauth_id) "
        f"VALUES ('{uid}', '{uid}@t.c', '{uid}', 'oauth2', {oauth_id})",
    )


def _favorito(engine, fid, uid):
    _sql(
        engine,
        "INSERT INTO favorites (id, user_id, media_type, media_id) "
        f"VALUES ('{fid}', '{uid}', 'movie', 'm')",
    )


def _episodio(engine, eid, path):
    _sql(
        engine,
        "INSERT INTO episodes (id, serie_id, path, filename) "
        f"VALUES ('{eid}', 's', '{path}', 'S01E01.mkv')",
    )


def test_integridad_conserva_huerfanos_y_obliga_a_las_filas_nuevas(base_vacia):
    url, engine = base_vacia
    _alembic(url, "upgrade", "0018_progress_unique")
    _favorito(engine, "huerfano", "no-existe")
    _sql(engine, "INSERT INTO series (id, name, path) VALUES ('s', 'S', '/s')")
    _episodio(engine, "e1", "/a/S01E01.mkv")
    _sql(
        engine,
        "INSERT INTO comments (id, user_id, movie_id) "
        "VALUES ('c', 'no-existe', 'm')",
    )

    _alembic(url, "upgrade", "head")

    assert _sql(engine, "SELECT id FROM favorites") == [("huerfano",)]
    with pytest.raises(IntegrityError):
        _favorito(engine, "nuevo", "tampoco-existe")
    _episodio(engine, "e2", "/b/S01E01.mkv")  # A-17: mismo nombre de archivo
    _usuario(engine, "u1", "'sub-1'")
    with pytest.raises(IntegrityError):
        _usuario(engine, "u2", "'sub-1'")
    _favorito(engine, "propio", "u1")
    _sql(engine, "DELETE FROM users WHERE id = 'u1'")
    assert _sql(engine, "SELECT id FROM favorites") == [("huerfano",)]


def test_integridad_se_detiene_ante_usuarios_oauth_duplicados(base_vacia):
    url, engine = base_vacia
    _alembic(url, "upgrade", "0018_progress_unique")
    _usuario(engine, "u1", "'sub-1'")
    _usuario(engine, "u2", "'sub-1'")

    resultado = _alembic(url, "upgrade", "head", check=False)

    assert resultado.returncode != 0
    assert "usuarios OAuth duplicados" in resultado.stderr
    assert len(_sql(engine, "SELECT id FROM users")) == 2


def test_las_fechas_existentes_se_interpretan_como_utc(base_vacia):
    url, engine = base_vacia
    _alembic(url, "upgrade", "0019_integrity")
    _usuario(engine, "u1")
    _sql(engine, "UPDATE users SET created_at = '2026-01-02 03:04:05'")

    _alembic(url, "upgrade", "head")

    assert _sql(
        engine,
        "SELECT created_at = TIMESTAMPTZ '2026-01-02 03:04:05+00' FROM users",
    ) == [(True,)]
    assert (
        _sql(
            engine,
            "SELECT table_name, column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' "
            "AND data_type = 'timestamp without time zone'",
        )
        == []
    )
    _alembic(url, "downgrade", "0019_integrity")


def test_se_recalcula_el_numero_de_respuestas_existente(base_vacia):
    url, engine = base_vacia
    _alembic(url, "upgrade", "0020_timestamptz")
    _usuario(engine, "u1")
    for cid, padre in (("c1", "NULL"), ("c2", "'c1'")):
        _sql(
            engine,
            "INSERT INTO comments (id, user_id, movie_id, parent_comment_id) "
            f"VALUES ('{cid}', 'u1', 'm', {padre})",
        )

    _alembic(url, "upgrade", "head")

    assert _sql(engine, "SELECT id, replies_count FROM comments ORDER BY id") == [
        ("c1", 1),
        ("c2", 0),
    ]


def test_propuestas_coincide_con_el_modelo_y_conserva_las_de_un_usuario_borrado(
    base_vacia,
):
    url, engine = base_vacia
    _alembic(url, "upgrade", "head")
    columnas = {c["name"] for c in sa.inspect(engine).get_columns("propuestas")}
    assert columnas == set(ProposalModel.__table__.columns.keys())

    _usuario(engine, "u1")
    _sql(
        engine,
        "INSERT INTO propuestas (id, titulo, user_id) VALUES ('p1', 'Dune', 'u1')",
    )
    assert _sql(engine, "SELECT estado FROM propuestas") == [("pendiente",)]
    _sql(engine, "DELETE FROM users WHERE id = 'u1'")
    assert _sql(engine, "SELECT user_id FROM propuestas") == [(None,)]
    _alembic(url, "downgrade", "0021_replies_count")
    assert not sa.inspect(engine).has_table("propuestas")


def test_un_fallo_de_alembic_muestra_su_salida_de_error():
    with pytest.raises(AssertionError, match="no_existe"):
        _alembic(_TEST_DATABASE_URL, "upgrade", "no_existe")


def test_el_subproceso_vuelca_la_traza_si_muere_por_una_senal():
    with patch("subprocess.run") as run:
        run.return_value.returncode = 0
        _alembic(_TEST_DATABASE_URL, "heads")

    assert run.call_args.kwargs["env"]["PYTHONFAULTHANDLER"] == "1"
