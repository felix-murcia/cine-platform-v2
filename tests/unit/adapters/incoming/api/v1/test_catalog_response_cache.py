from unittest.mock import Mock

from src.catalog.adapters.incoming.catalog_response_cache import read_through


def test_acierto_no_recalcula():
    compute, store = Mock(), Mock()

    assert read_through("guardado", compute, store, "x") == "guardado"
    compute.assert_not_called()
    store.assert_not_called()


def test_fallo_calcula_y_guarda():
    store = Mock()

    assert read_through(None, lambda: "nuevo", store, "x") == "nuevo"
    store.assert_called_once_with("nuevo")


def test_error_al_guardar_no_rompe_la_respuesta_y_se_registra(caplog):
    store = Mock(side_effect=RuntimeError("redis"))

    assert read_through(None, lambda: "nuevo", store, "recientes") == "nuevo"
    assert "recientes" in caplog.text
