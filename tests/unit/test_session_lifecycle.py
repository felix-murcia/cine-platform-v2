"""A-12: la sesión por petición se cierra siempre (ADR-014)."""

from unittest.mock import MagicMock, patch

import pytest
from adapters.incoming.api.v1 import deps


@pytest.mark.parametrize("dependencia", [deps.get_uow, deps.get_session])
@pytest.mark.parametrize("fallo", [None, RuntimeError("boom"), "commit"])
def test_la_sesion_se_cierra_siempre(dependencia, fallo):
    session = MagicMock()
    if fallo == "commit":
        session.commit.side_effect = RuntimeError("commit")
    with patch.object(deps, "new_session", return_value=session):
        generador = dependencia()
        next(generador)

        if isinstance(fallo, Exception):
            with pytest.raises(RuntimeError):
                generador.throw(fallo)
        elif fallo == "commit":
            with pytest.raises(RuntimeError):
                next(generador)
        else:
            next(generador, None)

    session.close.assert_called_once_with()
