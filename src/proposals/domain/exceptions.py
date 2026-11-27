from src.shared.exceptions import DomainException


class ProposalNotDeletableError(DomainException):
    """El autor solo puede borrar propuestas añadidas o rechazadas."""

    def __init__(self):
        super().__init__("Solo puedes eliminar propuestas añadidas o rechazadas")
