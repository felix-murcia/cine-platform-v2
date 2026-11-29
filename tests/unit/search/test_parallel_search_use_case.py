"""Tests para ParallelSearchUseCase (TDD: Red -> Green)."""
from unittest.mock import MagicMock

import pytest

from src.search.domain.models import SearchResult
from src.search.domain.ports.out import IIndexerService


class TestParallelSearchUseCase:
    def test_execute_llama_a_ambos_indexadores_en_paralelo(self):
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_prowlarr.search.return_value = [
            SearchResult(
                guid="g1", title="t1", indexer="prowlarr", size=100,
                seeders=10, leechers=1, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="prowlarr",
            )
        ]
        mock_jackett = MagicMock(spec=IIndexerService)
        mock_jackett.search.return_value = [
            SearchResult(
                guid="g2", title="t2", indexer="jackett", size=200,
                seeders=5, leechers=2, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="jackett",
            )
        ]
        uc = ParallelSearchUseCase(prowlarr=mock_prowlarr, jackett=mock_jackett)
        results = uc.execute("inception", limit=10)

        assert len(results) == 2
        mock_prowlarr.search.assert_called_once_with(query="inception", limit=10)
        mock_jackett.search.assert_called_once_with(query="inception", limit=10)

    def test_execute_ordena_por_seeders_descendente(self):
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_prowlarr.search.return_value = [
            SearchResult(
                guid="g1", title="low", indexer="prowlarr", size=100,
                seeders=5, leechers=1, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="prowlarr",
            )
        ]
        mock_jackett = MagicMock(spec=IIndexerService)
        mock_jackett.search.return_value = [
            SearchResult(
                guid="g2", title="high", indexer="jackett", size=200,
                seeders=42, leechers=2, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="jackett",
            )
        ]
        uc = ParallelSearchUseCase(prowlarr=mock_prowlarr, jackett=mock_jackett)
        results = uc.execute("inception", limit=10)

        assert len(results) == 2
        assert results[0].title == "high"
        assert results[0].seeders == 42
        assert results[1].title == "low"
        assert results[1].seeders == 5

    def test_execute_query_vacio_lanza_value_error(self):
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_jackett = MagicMock(spec=IIndexerService)
        uc = ParallelSearchUseCase(prowlarr=mock_prowlarr, jackett=mock_jackett)

        with pytest.raises(ValueError):
            uc.execute("")
        with pytest.raises(ValueError):
            uc.execute("   ")
        mock_prowlarr.search.assert_not_called()
        mock_jackett.search.assert_not_called()

    def test_execute_limita_resultados_tras_mezcla(self):
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_prowlarr.search.return_value = [
            SearchResult(
                guid=f"g{i}", title=f"t{i}", indexer="prowlarr", size=100,
                seeders=100 - i, leechers=1, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="prowlarr",
            )
            for i in range(5)
        ]
        mock_jackett = MagicMock(spec=IIndexerService)
        mock_jackett.search.return_value = []
        uc = ParallelSearchUseCase(prowlarr=mock_prowlarr, jackett=mock_jackett)
        results = uc.execute("inception", limit=3)

        assert len(results) == 3
        assert results[0].seeders == 100
        assert results[1].seeders == 99
        assert results[2].seeders == 98

    def test_execute_con_prowlarr_deshabilitado_no_llama_a_prowlarr(self):
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_prowlarr.search.return_value = [
            SearchResult(
                guid="g1", title="prowlarr-result", indexer="prowlarr", size=100,
                seeders=10, leechers=1, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="prowlarr",
            )
        ]
        mock_jackett = MagicMock(spec=IIndexerService)
        mock_jackett.search.return_value = [
            SearchResult(
                guid="g2", title="jackett-result", indexer="jackett", size=200,
                seeders=20, leechers=2, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="jackett",
            )
        ]
        uc = ParallelSearchUseCase(
            prowlarr=mock_prowlarr, jackett=mock_jackett,
            prowlarr_enabled=False, jackett_enabled=True,
        )
        results = uc.execute("inception", limit=10)

        assert len(results) == 1
        assert results[0].title == "jackett-result"
        mock_prowlarr.search.assert_not_called()
        mock_jackett.search.assert_called_once_with(query="inception", limit=10)

    def test_execute_con_jackett_deshabilitado_no_llama_a_jackett(self):
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_prowlarr.search.return_value = [
            SearchResult(
                guid="g1", title="prowlarr-result", indexer="prowlarr", size=100,
                seeders=10, leechers=1, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="prowlarr",
            )
        ]
        mock_jackett = MagicMock(spec=IIndexerService)
        mock_jackett.search.return_value = [
            SearchResult(
                guid="g2", title="jackett-result", indexer="jackett", size=200,
                seeders=20, leechers=2, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="jackett",
            )
        ]
        uc = ParallelSearchUseCase(
            prowlarr=mock_prowlarr, jackett=mock_jackett,
            prowlarr_enabled=True, jackett_enabled=False,
        )
        results = uc.execute("inception", limit=10)

        assert len(results) == 1
        assert results[0].title == "prowlarr-result"
        mock_prowlarr.search.assert_called_once_with(query="inception", limit=10)
        mock_jackett.search.assert_not_called()

    def test_execute_con_ambos_deshabilitados_devuelve_lista_vacia(self):
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_jackett = MagicMock(spec=IIndexerService)
        uc = ParallelSearchUseCase(
            prowlarr=mock_prowlarr, jackett=mock_jackett,
            prowlarr_enabled=False, jackett_enabled=False,
        )
        results = uc.execute("inception", limit=10)

        assert results == []
        mock_prowlarr.search.assert_not_called()
        mock_jackett.search.assert_not_called()

    def test_execute_valores_por_defecto_ambos_habilitados(self):
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_prowlarr.search.return_value = [
            SearchResult(
                guid="g1", title="prowlarr-result", indexer="prowlarr", size=100,
                seeders=10, leechers=1, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="prowlarr",
            )
        ]
        mock_jackett = MagicMock(spec=IIndexerService)
        mock_jackett.search.return_value = [
            SearchResult(
                guid="g2", title="jackett-result", indexer="jackett", size=200,
                seeders=20, leechers=2, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="jackett",
            )
        ]
        uc = ParallelSearchUseCase(prowlarr=mock_prowlarr, jackett=mock_jackett)
        results = uc.execute("inception", limit=10)

        assert len(results) == 2
        mock_prowlarr.search.assert_called_once_with(query="inception", limit=10)
        mock_jackett.search.assert_called_once_with(query="inception", limit=10)

    def test_execute_mezcla_resultados_de_ambos_indexadores(self):
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_prowlarr.search.return_value = [
            SearchResult(
                guid="g1", title="prowlarr-result", indexer="prowlarr", size=100,
                seeders=10, leechers=1, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="prowlarr",
            )
        ]
        mock_jackett = MagicMock(spec=IIndexerService)
        mock_jackett.search.return_value = [
            SearchResult(
                guid="g2", title="jackett-result", indexer="jackett", size=200,
                seeders=20, leechers=2, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="jackett",
            )
        ]
        uc = ParallelSearchUseCase(prowlarr=mock_prowlarr, jackett=mock_jackett)
        results = uc.execute("inception", limit=10)

        sources = {r.source for r in results}
        assert sources == {"prowlarr", "jackett"}
        titles = {r.title for r in results}
        assert titles == {"prowlarr-result", "jackett-result"}

    def test_execute_fallo_parcial_devuelve_resultados_del_indexador_sano(self):
        """Un indexador caído no debe tirar los resultados del que sí responde."""
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        from src.search.domain.errors import IndexerUnavailableError

        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_prowlarr.search.side_effect = IndexerUnavailableError(
            "prowlarr", "HTTP 400"
        )
        mock_jackett = MagicMock(spec=IIndexerService)
        mock_jackett.search.return_value = [
            SearchResult(
                guid="g2", title="jackett-result", indexer="jackett", size=200,
                seeders=20, leechers=2, magnet_url="m", torrent_url="t",
                publish_date="d", categories=["c"], source="jackett",
            )
        ]
        uc = ParallelSearchUseCase(prowlarr=mock_prowlarr, jackett=mock_jackett)
        results = uc.execute("inception", limit=10)

        assert [r.title for r in results] == ["jackett-result"]

    def test_execute_todos_los_indexadores_caidos_lanza_indexer_unavailable(self):
        """Si ningún indexador responde, el fallo se propaga (no se simula 0 resultados)."""
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        from src.search.domain.errors import IndexerUnavailableError

        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_prowlarr.search.side_effect = IndexerUnavailableError(
            "prowlarr", "HTTP 400"
        )
        mock_jackett = MagicMock(spec=IIndexerService)
        mock_jackett.search.side_effect = IndexerUnavailableError(
            "jackett", "timeout"
        )
        uc = ParallelSearchUseCase(prowlarr=mock_prowlarr, jackett=mock_jackett)

        with pytest.raises(IndexerUnavailableError) as exc_info:
            uc.execute("inception", limit=10)

        detalle = str(exc_info.value)
        assert "prowlarr" in detalle
        assert "jackett" in detalle

    def test_execute_indexador_sano_que_devuelve_vacio_no_es_un_fallo(self):
        """Un indexador que responde sin resultados no debe convertirse en error."""
        from src.search.application.use_cases.parallel_search import (
            ParallelSearchUseCase,
        )
        mock_prowlarr = MagicMock(spec=IIndexerService)
        mock_prowlarr.search.return_value = []
        mock_jackett = MagicMock(spec=IIndexerService)
        mock_jackett.search.return_value = []
        uc = ParallelSearchUseCase(prowlarr=mock_prowlarr, jackett=mock_jackett)

        assert uc.execute("inception", limit=10) == []


@pytest.mark.parametrize(
    ("seeders", "leechers"), [(0, 0), (None, 0), (-1, 0), (5, 5), (5, 9)]
)
def test_descarta_si_los_seeders_no_superan_a_los_leechers(seeders, leechers):
    """Hallazgo 77: solo se ofrece un torrent con más seeders que leechers."""
    from src.search.application.use_cases.parallel_search import (
        ParallelSearchUseCase,
    )

    def result(title, seeders, leechers=0):
        return SearchResult(
            guid=title,
            title=title,
            indexer="i",
            seeders=seeders,
            leechers=leechers,
        )

    indexer = MagicMock(spec=IIndexerService)
    indexer.search.return_value = [result("muerto", seeders, leechers), result("vivo", 1)]
    use_case = ParallelSearchUseCase(
        prowlarr=indexer, jackett=indexer, jackett_enabled=False
    )

    assert [r.title for r in use_case.execute("x", limit=5)] == ["vivo"]
