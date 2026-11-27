from unittest.mock import Mock

import pytest
from src.catalog.application.use_cases.delete_serie import DeleteSerieUseCase
from src.shared.exceptions import NotFoundException


def test_borra_la_serie():
    writer = Mock()
    writer.delete.return_value = True

    DeleteSerieUseCase(writer).execute("1")

    writer.delete.assert_called_once_with("1")


def test_serie_inexistente():
    writer = Mock()
    writer.delete.return_value = False

    with pytest.raises(NotFoundException):
        DeleteSerieUseCase(writer).execute("1")
