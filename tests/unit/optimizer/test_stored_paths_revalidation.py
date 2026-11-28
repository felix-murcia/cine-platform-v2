"""Hallazgo 66: lo guardado en BD se revalida al arrancar (retry/resume)."""

from unittest.mock import MagicMock

import pytest
from src.optimizer.adapters.outgoing.input_files import FilesystemInputFiles
from src.optimizer.adapters.outgoing.optimized_library import (
    FilesystemOptimizedLibrary,
)
from src.optimizer.application.services.start_optimization import StartOptimization
from src.optimizer.domain.models import OptimizationJob


def test_una_entrada_fuera_de_las_carpetas_permitidas_no_es_valida(tmp_path):
    allowed, outside = tmp_path / "ok", tmp_path / "fuera"
    for folder in (allowed, outside):
        folder.mkdir()
        (folder / "v.mkv").write_bytes(b"x")
    files = FilesystemInputFiles([], allowed_bases=[str(allowed)])

    assert files.is_file(str(allowed / "v.mkv")) is True
    assert files.is_file(str(outside / "v.mkv")) is False
    assert files.is_file(f"{allowed}/../fuera/v.mkv") is False


@pytest.mark.parametrize("category", ["/etc", "..", "a/../.."])
def test_el_destino_rechaza_una_categoria_que_no_es_un_nombre(category):
    job = OptimizationJob(id="j", category=category, filename="v")

    with pytest.raises(ValueError, match="Categoría"):
        FilesystemOptimizedLibrary("/m").destination(job)


def test_un_trabajo_con_categoria_invalida_falla_sin_codificar():
    job = OptimizationJob(id="j", category="/etc", input_path="/downloads/v.mkv")
    queue, runner, resolve = MagicMock(), MagicMock(), MagicMock()
    queue.get_status.return_value = job
    resolve.execute.return_value = job.input_path
    starter = StartOptimization(
        queue,
        MagicMock(),
        FilesystemOptimizedLibrary("/m"),
        resolve,
        MagicMock(),
        runner,
        MagicMock(),
        MagicMock(),
    )

    starter.execute("j")

    assert job.status == "failed"
    assert "Categoría" in job.error_message
    runner.run.assert_not_called()
