"""C-10: metadata_source de las series se persiste."""

import pytest
from src.catalog.adapters.persistence.serie_repository import (
    PostgresSerieRepository,
)
from src.catalog.domain.models import Serie


@pytest.mark.parametrize("operacion", ["save", "update"])
def test_metadata_source_se_persiste(session, operacion):
    repo = PostgresSerieRepository(session, auto_commit=False)
    serie = repo.save(
        Serie(
            name="X",
            path="/x",
            metadata_source="imdb" if operacion == "save" else "local",
        )
    )
    if operacion == "update":
        serie.metadata_source = "imdb"
        repo.update(serie)
    session.flush()
    session.expire_all()

    assert repo.get_by_id(str(serie.id)).metadata_source == "imdb"
