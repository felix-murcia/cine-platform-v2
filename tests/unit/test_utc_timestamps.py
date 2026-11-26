"""M-18: todas las fechas son UTC con zona."""

from datetime import UTC, timedelta

import infrastructure.database.models  # noqa: F401  (registra las tablas)
from infrastructure.database.models.base import Base
from sqlalchemy import DateTime
from src.comments.domain.models import Comment
from src.optimizer.domain.models import OptimizationJob
from src.player.domain.models import Progress, WatchHistory
from src.watchlist.domain.models import Favorite


def test_ninguna_columna_de_fecha_es_naive():
    naive = [
        f"{tabla.name}.{columna.name}"
        for tabla in Base.metadata.sorted_tables
        for columna in tabla.columns
        if isinstance(columna.type, DateTime) and not columna.type.timezone
    ]
    assert naive == []


def test_el_dominio_genera_fechas_utc_en_cada_instancia():
    progreso = Progress()
    progreso.update_position(1)
    trabajo = OptimizationJob()
    trabajo.start()
    fechas = [
        progreso.last_watched,
        progreso.updated_at,
        trabajo.started_at,
        Comment().created_at,
        Favorite().created_at,
        WatchHistory().watch_date,
    ]

    assert {f.utcoffset() for f in fechas} == {timedelta(0)}
    assert Comment().created_at > fechas[3]
    assert fechas[3].tzinfo is UTC
