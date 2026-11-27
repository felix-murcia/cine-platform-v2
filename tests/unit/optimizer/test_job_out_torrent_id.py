"""«Reintentar» necesita el torrent_id del trabajo."""

from src.optimizer.adapters.incoming.optimizer import _job_out
from src.optimizer.domain.models import OptimizationJob


def test_el_trabajo_expone_su_torrent_id():
    assert _job_out(OptimizationJob(torrent_id="7")).torrent_id == "7"
