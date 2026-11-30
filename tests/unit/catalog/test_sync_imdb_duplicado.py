"""Dos archivos con el mismo imdb_id no se pisan (hallazgo 102)."""

from unittest.mock import MagicMock

from src.catalog.adapters.persistence.serie_model import SerieModel
from src.catalog.application.services.movie_sync_processor import MovieSyncProcessor
from src.catalog.application.use_cases.sync_catalog import SyncResult
from src.catalog.domain.models import Movie


def _store(existing_file_exists: bool):
    existing = Movie(title="Uno", path="/m/uno.mkv", filename="uno.mkv", imdb_id="tt1")
    reader, writer, files = MagicMock(), MagicMock(), MagicMock()
    reader.get_by_imdb_id.return_value = existing
    files.exists.return_value = existing_file_exists
    processor = MovieSyncProcessor(
        reader,
        writer,
        MagicMock(),
        MagicMock(),
        MagicMock(),
        lambda _: None,
        lambda _: False,
        lambda: None,
        files=files,
    )
    result = SyncResult()
    new = Movie(title="Dos", path="/m/dos.mkv", filename="dos.mkv", imdb_id="tt1")
    processor._store(new, result)
    return existing, writer, result


def test_no_sobrescribe_si_el_archivo_registrado_sigue_existiendo():
    existing, writer, result = _store(existing_file_exists=True)

    writer.update.assert_not_called()
    writer.save.assert_not_called()
    assert existing.path == "/m/uno.mkv"
    assert result.skipped == 1
    assert result.errors[0]["file"] == "/m/dos.mkv"
    assert "tt1" in result.errors[0]["error"]


def test_actualiza_si_el_archivo_registrado_ya_no_existe():
    existing, writer, result = _store(existing_file_exists=False)

    writer.update.assert_called_once_with(existing)
    assert existing.path == "/m/dos.mkv"
    assert result.updated == 1


def test_el_imdb_id_de_las_series_es_unico():
    constraints = {c.name for c in SerieModel.__table__.constraints}

    assert "unique_series_imdb_id" in constraints
