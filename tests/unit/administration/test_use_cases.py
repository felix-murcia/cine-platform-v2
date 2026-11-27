"""Casos de uso del panel de administración (H-01)."""

from unittest.mock import Mock

import pytest
from src.administration.application.use_cases.check_services import (
    CheckServicesUseCase,
)
from src.administration.application.use_cases.get_admin_stats import (
    GetAdminStatsUseCase,
)
from src.administration.domain.models import DiskSpace, ServiceStatus


def test_un_servicio_que_falla_no_impide_comprobar_los_demas(caplog):
    result = CheckServicesUseCase(
        {
            "roto": Mock(side_effect=RuntimeError("secreto")),
            "sano": lambda: ServiceStatus(True, "Operativo"),
        }
    ).execute()

    assert result["roto"] == ServiceStatus(False, "RuntimeError")
    assert result["sano"].ok
    assert "roto" in caplog.text


def _statistics():
    source = Mock()
    source.count_movies.return_value = 2
    source.count_series.return_value = 3
    source.count_users.return_value = 4
    source.count_completed_optimizations.return_value = 5
    return source


@pytest.mark.parametrize("used,estado", [(50, "ok"), (80, "warn"), (95, "danger")])
def test_estadisticas_con_estado_del_disco(used, estado):
    stats = GetAdminStatsUseCase(
        _statistics(), lambda: DiskSpace(total=100, used=used, free=100 - used)
    ).execute()

    assert (stats["movies"], stats["series"], stats["users"]) == (2, 3, 4)
    assert stats["optimizations"] == 5
    assert stats["storage_used"] == f"{used}.0 B"
    assert stats["storage_percent"] == used
    assert stats["storage_status"] == estado


def test_una_metrica_que_falla_conserva_su_valor_por_defecto():
    source = _statistics()
    source.count_movies.side_effect = RuntimeError("bd")

    stats = GetAdminStatsUseCase(source, Mock(side_effect=OSError("disco"))).execute()

    assert (stats["movies"], stats["series"]) == (0, 3)
    assert (stats["storage_used"], stats["storage_status"]) == ("0 B", "ok")
