"""Dobles en memoria de los lectores de catálogo.

Cada consulta responde según el contenido cargado, como lo haría el repositorio.
"""

from unittest.mock import Mock

from src.catalog.domain.models import CatalogEntryRef
from src.catalog.domain.ports.out.repositories import IMovieReader, ISerieReader


def cargar(reader: Mock, items) -> None:
    """Añade entradas al catálogo del doble."""
    reader.contenido.extend(i for i in items if i not in reader.contenido)


def solo_por_nombre(reader: Mock) -> None:
    """Excluye el contenido del backfill y de la limpieza de huérfanos."""
    reader.list_by_metadata_source.side_effect = lambda _: []
    reader.list_file_refs.side_effect = list


def _por_origen(contenido, source):
    return [i for i in contenido if getattr(i, "metadata_source", "local") == source]


def lector_peliculas(items=()) -> Mock:
    reader = Mock(spec=IMovieReader)
    reader.contenido = list(items)
    reader.get_by_imdb_id.return_value = None
    reader.find_by_filename.side_effect = lambda filename: next(
        (m for m in reader.contenido if m.filename == filename), None
    )
    reader.find_by_title_and_year.side_effect = lambda title, year: [
        m
        for m in reader.contenido
        if m.title.casefold() == title.casefold() and m.year == year
    ]
    reader.list_by_metadata_source.side_effect = lambda source: _por_origen(
        reader.contenido, source
    )
    reader.list_file_refs.side_effect = lambda: [
        CatalogEntryRef(m.id, m.title, m.path) for m in reader.contenido
    ]
    return reader


def lector_series(items=()) -> Mock:
    reader = Mock(spec=ISerieReader)
    reader.contenido = list(items)
    reader.find_by_name.side_effect = lambda name: next(
        (s for s in reader.contenido if s.name == name), None
    )
    reader.list_by_metadata_source.side_effect = lambda source: _por_origen(
        reader.contenido, source
    )
    reader.list_all.side_effect = lambda: list(reader.contenido)
    reader.list_file_refs.side_effect = lambda: [
        CatalogEntryRef(s.id, s.name, s.path) for s in reader.contenido
    ]
    return reader
