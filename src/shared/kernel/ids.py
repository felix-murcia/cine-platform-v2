"""Identificadores del dominio recibidos como texto."""

from uuid import UUID

from src.shared.exceptions import ValidationException


def parse_id(value: str, field: str) -> UUID:
    try:
        return UUID(value)
    except ValueError as error:
        raise ValidationException(f"{field} no es un identificador válido") from error
