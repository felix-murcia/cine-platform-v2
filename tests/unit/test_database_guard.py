"""Tests de la guardia de base de datos de tests.

Verifica que `_assert_safe_test_database` rechaza cualquier base que no sea
desechable (cine_platform_test, *_test, *_tests), evitando que la suite
ejecute create_all/drop_all sobre la base de desarrollo o produccion.
"""
import pytest

from tests.conftest import _assert_safe_test_database


class TestAssertSafeTestDatabase:
    def test_rechaza_base_de_desarrollo_cine_platform(self) -> None:
        """La base de desarrollo (cine_platform) debe ser rechazada."""
        with pytest.raises(RuntimeError, match="no-test"):
            _assert_safe_test_database(
                "postgresql://cine_user:dev_pass@localhost:5440/cine_platform"
            )

    def test_rechaza_base_sin_nombre_de_test(self) -> None:
        """Cualquier base cuyo nombre no termine en _test es rechazada."""
        with pytest.raises(RuntimeError, match="no-test"):
            _assert_safe_test_database(
                "postgresql://user:pass@localhost:5432/produccion"
            )

    def test_rechaza_url_none(self) -> None:
        """Una URL ausente debe ser rechazada."""
        with pytest.raises(RuntimeError):
            _assert_safe_test_database(None)

    def test_rechaza_url_no_postgresql(self) -> None:
        """Solo se aceptan URLs postgresql://."""
        with pytest.raises(RuntimeError, match="PostgreSQL real"):
            _assert_safe_test_database("sqlite:///:memory:")

    def test_acepta_cine_platform_test(self) -> None:
        """cine_platform_test es una base de test valida."""
        assert _assert_safe_test_database(
            "postgresql://cine_user:dev_pass@localhost:5440/cine_platform_test"
        ) == "postgresql://cine_user:dev_pass@localhost:5440/cine_platform_test"

    def test_acepta_sufijo_test(self) -> None:
        """Cualquier base terminada en _test es aceptada."""
        assert _assert_safe_test_database(
            "postgresql://user:pass@localhost:5432/cine_platform_tests"
        ).endswith("_tests")
