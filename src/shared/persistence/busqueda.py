"""Búsqueda por subcadena que ignora tildes y mayúsculas."""

from sqlalchemy import literal
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.functions import GenericFunction
from sqlalchemy.types import String


class sin_tildes(GenericFunction):
    """unaccent() en PostgreSQL; en otros motores deja el texto igual."""

    type = String()
    inherit_cache = True


@compiles(sin_tildes)
def _sin_cambios(element, compiler, **kw):
    return compiler.process(element.clauses, **kw)


@compiles(sin_tildes, "postgresql")
def _unaccent(element, compiler, **kw):
    return f"unaccent({compiler.process(element.clauses, **kw)})"


def contiene(columna, texto: str):
    """Condición «columna contiene texto», con los comodines como literales."""
    patron = texto.replace("/", "//").replace("%", "/%").replace("_", "/_")
    return sin_tildes(columna).ilike(sin_tildes(literal(f"%{patron}%")), escape="/")
