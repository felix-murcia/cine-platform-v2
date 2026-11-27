"""Tests para la guarda DDL que protege la BD real."""

import os
import pytest

from src.shared.persistence.db_guard import (
    assert_safe_database,
    validate_test_database_url,
    _db_name_from_url,
    _FORBIDDEN_DATABASES,
    _ALLOWED_SUFFIXES,
    _ALLOWED_NAMES,
)


def test_assert_safe_database_bloquea_bd_real():
    """assert_safe_database lanza si la URL apunta a cine_platform."""
    os.environ["DATABASE_URL"] = "postgresql://user:pass@host/cine_platform"
    with pytest.raises(RuntimeError, match="OPERACIÓN BLOQUEADA"):
        assert_safe_database(os.getenv("DATABASE_URL"))


def test_assert_safe_database_permite_bd_test():
    """assert_safe_database permite bases con sufijo _test."""
    assert_safe_database("postgresql://user:pass@host/cine_platform_test")
    assert_safe_database("postgresql://user:pass@host/cine_test")
    assert_safe_database("postgresql://user:pass@host/my_test")


def test_db_name_from_url():
    """Extrae el nombre de la base de datos de la URL."""
    assert _db_name_from_url("postgresql://user:pass@host/cine_platform") == "cine_platform"
    assert _db_name_from_url("postgresql://user:pass@host/cine_platform_test") == "cine_platform_test"
    assert _db_name_from_url("postgresql://user:pass@host/") == ""


def test_forbidden_databases():
    """cine_platform está en la lista de prohibidas."""
    assert "cine_platform" in _FORBIDDEN_DATABASES


def test_allowed_suffixes():
    """Sufijos permitidos para BD de test."""
    assert "_test" in _ALLOWED_SUFFIXES
    assert "_tests" in _ALLOWED_SUFFIXES


def test_allowed_names():
    """Nombres exactos permitidos."""
    assert "cine_platform_test" in _ALLOWED_NAMES
    assert "cine_test" in _ALLOWED_NAMES
    assert "cine_tests" in _ALLOWED_NAMES


def test_validate_test_database_url():
    """validate_test_database_url devuelve URL segura o lanza."""
    os.environ["TEST_DATABASE_URL"] = "postgresql://user:pass@host/cine_platform_test"
    url = validate_test_database_url()
    assert url == "postgresql://user:pass@host/cine_platform_test"

    os.environ["TEST_DATABASE_URL"] = "postgresql://user:pass@host/cine_platform"
    with pytest.raises(RuntimeError):
        validate_test_database_url()
