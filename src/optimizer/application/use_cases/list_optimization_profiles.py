"""Caso de uso: listar perfiles de optimización disponibles."""

from src.optimizer.domain.models.optimization_profile import list_profiles


class ListOptimizationProfilesUseCase:
    """Devuelve los perfiles de optimización de video configurados en el sistema."""

    def execute(self) -> list[dict]:
        """Retorna una lista de perfiles con id, nombre, descripción y parámetros."""
        return [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "parameters": dict(p.parameters),
            }
            for p in list_profiles()
        ]
