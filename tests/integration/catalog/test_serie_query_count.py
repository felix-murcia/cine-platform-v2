"""Los listados de series no deben lanzar una consulta por serie (A-13)."""

import pytest
from adapters.outgoing.repositories.postgresql.serie_repository import (
    PostgresSerieRepository,
)
from sqlalchemy import event
from src.catalog.domain.models import Episode, Serie


@pytest.mark.parametrize(
    "listar",
    [
        lambda r: r.list_all(),
        lambda r: r.list_paginated(limit=10, offset=0)[0],
        lambda r: r.get_by_genre("drama"),
        lambda r: r.search("Serie"),
        lambda r: r.search_paginated("Serie", limit=10, offset=0)[0],
    ],
    ids=["list_all", "list_paginated", "get_by_genre", "search", "search_paginated"],
)
def test_consultas_constantes_al_listar(session, connection, listar):
    repo = PostgresSerieRepository(session)
    for i in range(5):
        episode = Episode(season=1, episode_number=1, title="p", filename=f"n1-{i}.mkv")
        repo.save(
            Serie(name=f"Serie {i}", genre="drama", path=f"/s/{i}", episodes=[episode])
        )
    session.expunge_all()
    consultas = []

    def anotar(conn, cursor, statement, *args):
        if statement.lstrip().upper().startswith("SELECT"):
            consultas.append(statement)

    event.listen(connection, "before_cursor_execute", anotar)
    try:
        series = listar(repo)
    finally:
        event.remove(connection, "before_cursor_execute", anotar)

    assert [len(s.episodes) for s in series] == [1] * 5
    # Como máximo: total, series y episodios.
    assert len(consultas) <= 3
