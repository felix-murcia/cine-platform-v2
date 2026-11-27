"""La sincronización deshace y confirma a través de la unidad de trabajo."""

from unittest.mock import AsyncMock, Mock

import pytest

from tests.unit.catalog.test_sync_catalog_execute_characterization import (
    _make_use_case,
)


@pytest.mark.asyncio
async def test_un_fallo_deshace_por_la_unidad_de_trabajo():
    uow = Mock()
    use_case, mocks = _make_use_case(unit_of_work=uow)
    use_case._find_all_video_files = lambda base: ["/m/a.mp4"] if base else []
    use_case._movies_folder, use_case._series_folder = "/m", None
    use_case._sync_single_movie = AsyncMock(side_effect=RuntimeError("boom"))

    await use_case.execute()

    uow.rollback.assert_called_once_with()
    mocks["movie_writer"].rollback.assert_not_called()


@pytest.mark.asyncio
async def test_la_limpieza_de_huerfanos_queda_confirmada():
    llamadas = Mock()
    use_case, _ = _make_use_case(unit_of_work=llamadas.uow)
    use_case._find_all_video_files = lambda base: []
    use_case._cache_invalidator = llamadas.cache

    await use_case.execute()

    assert [c[0] for c in llamadas.mock_calls] == ["uow.commit", "cache.invalidate_all"]
