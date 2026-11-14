"""Tests unitarios para ListOptimizationProfilesUseCase (TDD: Red -> Green)."""
from src.optimizer.application.use_cases.list_optimization_profiles import (
    ListOptimizationProfilesUseCase,
)


class TestListOptimizationProfilesUseCase:
    def test_execute_devuelve_cinco_perfiles(self):
        uc = ListOptimizationProfilesUseCase()
        result = uc.execute()

        assert isinstance(result, list)
        assert len(result) == 5

    def test_execute_perfiles_tienen_campos_requeridos(self):
        uc = ListOptimizationProfilesUseCase()
        result = uc.execute()

        ids = {p["id"] for p in result}
        assert ids == {"ultra_fast", "fast", "balanced", "high_quality", "master"}

        for p in result:
            assert "id" in p
            assert "name" in p
            assert "description" in p
            assert "parameters" in p
            params = p["parameters"]
            assert "crf" in params
            assert "resolution" in params
            assert "preset" in params

    def test_execute_balanced_es_predeterminado(self):
        uc = ListOptimizationProfilesUseCase()
        result = uc.execute()

        by_id = {p["id"]: p for p in result}
        assert by_id["balanced"]["parameters"]["crf"] == 20
        assert by_id["ultra_fast"]["parameters"]["crf"] > by_id["master"]["parameters"]["crf"]
