"""Parámetros de paginación opcional: sin ellos se devuelve el listado completo."""

from typing import Annotated

from fastapi import Query

OptionalLimit = Annotated[int | None, Query(ge=1, le=100)]
OptionalOffset = Annotated[int | None, Query(ge=0)]
