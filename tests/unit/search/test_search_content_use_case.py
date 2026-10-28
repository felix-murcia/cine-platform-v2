"""Tests para SearchContentUseCase."""
from unittest.mock import MagicMock

import pytest

from src.search.domain.models import SearchResult
from src.search.domain.ports.out import IIndexerService


class TestSearchContentUseCase:
    def test_execute_delegates_to_indexer(self):
        from src.search.application.use_cases.search_content import SearchContentUseCase
        mock_indexer = MagicMock(spec=IIndexerService)
        mock_indexer.search.return_value = [
            SearchResult(
                guid="g1", title="t1", indexer="i1", size=100, seeders=5, leechers=1,
                magnet_url="m", torrent_url="t", publish_date="d", categories=["c"], source="prowlarr"
            )
        ]
        uc = SearchContentUseCase(mock_indexer)
        results = uc.execute("query", limit=10)
        assert len(results) == 1
        mock_indexer.search.assert_called_once_with(query="query", limit=10)

    def test_execute_empty_query_raises(self):
        from src.search.application.use_cases.search_content import SearchContentUseCase
        mock_indexer = MagicMock(spec=IIndexerService)
        uc = SearchContentUseCase(mock_indexer)
        with pytest.raises(ValueError):
            uc.execute("   ")
        mock_indexer.search.assert_not_called()

    def test_health_delegates(self):
        from src.search.application.use_cases.search_content import SearchContentUseCase
        mock_indexer = MagicMock(spec=IIndexerService)
        mock_indexer.health.return_value = True
        uc = SearchContentUseCase(mock_indexer)
        assert uc.health() is True
        mock_indexer.health.assert_called_once()
