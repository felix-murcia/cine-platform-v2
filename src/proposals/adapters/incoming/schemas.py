"""Esquemas HTTP del contexto proposals."""

from pydantic import BaseModel


class PropuestaCreate(BaseModel):
    titulos: list[str]


class PropuestaUpdate(BaseModel):
    estado: str | None = None
    notas_admin: str | None = None
