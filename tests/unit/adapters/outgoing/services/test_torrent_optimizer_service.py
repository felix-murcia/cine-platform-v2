"""Tests unitarios para TorrentOptimizerService: flujo asíncrono como legacy (RED)."""
from unittest.mock import MagicMock, patch

import pytest

from adapters.outgoing.services.torrent_optimizer_service import TorrentOptimizerService
from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationQueue, IOptimizerAPI


class TestTorrentOptimizerServiceStartOptimization:
    def setup_method(self):
        self.mock_queue = MagicMock(spec=IOptimizationQueue)
        self.mock_api = MagicMock(spec=IOptimizerAPI)
        self.service = TorrentOptimizerService(
            queue=self.mock_queue,
            api=self.mock_api,
            transmission_client=None,
        )

    def test_start_optimization_define_shared_input_y_output(self):
        """start_optimization debe computar shared_input y shared_output antes de lanzar hilos."""
        job = OptimizationJob(
            id="job-1",
            input_path="/downloads/pelicula.mkv",
            output_path="/downloads/pelicula.optimized.mkv",
            profile="balanced",
            torrent_id="1",
        )
        self.mock_queue.get_status.return_value = job
        self.mock_api.start_optimization.return_value = "proc-abc"

        with patch.object(
            self.service, "_is_usable_input_file", return_value=True
        ), patch.object(self.service, "_call_api_start") as mock_call_api:
            self.service.start_optimization("job-1")

        # Verificar que _call_api_start fue llamado con shared_input y shared_output definidos
        mock_call_api.assert_called_once()
        args = mock_call_api.call_args[0]
        assert args[0] == "job-1"  # job_id
        assert args[1] == job.started_at  # intento
        assert args[2] == "/shared/input/pelicula.mkv"  # shared_input
        assert args[3] == "/shared/outputs/Pelicula-optimized.mp4"  # shared_output
        assert isinstance(args[4], list)  # params

    def test_start_optimization_llama_a_api_con_params_correctos(self):
        """Los params de FFmpeg deben coincidir con legacy: h264_nvenc, p4, cq 23, aac 128k."""
        job = OptimizationJob(
            id="job-1",
            input_path="/downloads/pelicula.mkv",
            output_path="/downloads/pelicula.optimized.mkv",
            profile="balanced",
            torrent_id="1",
        )
        self.mock_queue.get_status.return_value = job
        self.mock_api.start_optimization.return_value = "proc-abc"

        with patch.object(
            self.service, "_is_usable_input_file", return_value=True
        ), patch.object(self.service, "_call_api_start") as mock_call_api:
            self.service.start_optimization("job-1")

        args = mock_call_api.call_args[0]
        params = args[4]
        assert "-c:v" in params
        assert "h264_nvenc" in params
        assert "-preset" in params
        assert "p4" in params
        assert "-cq" in params
        assert "23" in params
        assert "-c:a" in params
        assert "aac" in params
        assert "-b:a" in params
        assert "128k" in params
        assert "-movflags" in params
        assert "+faststart" in params

    def test_start_optimization_no_borra_job_si_no_hay_paths(self):
        """Si no se resuelven paths, el job queda en queued y no se lanzan hilos."""
        job = OptimizationJob(
            id="job-1", input_path=None, output_path=None, profile="balanced"
        )
        self.mock_queue.get_status.return_value = job

        with patch.object(self.service, "_call_api_start") as mock_call_api:
            with patch.object(self.service, "_monitor_optimization") as mock_monitor:
                result = self.service.start_optimization("job-1")

        assert result == "job-1"
        mock_call_api.assert_not_called()
        mock_monitor.assert_not_called()


class TestTorrentOptimizerServiceCallApiStart:
    def setup_method(self):
        self.mock_queue = MagicMock(spec=IOptimizationQueue)
        self.mock_api = MagicMock(spec=IOptimizerAPI)
        self.service = TorrentOptimizerService(
            queue=self.mock_queue,
            api=self.mock_api,
            transmission_client=None,
        )

    def test_call_api_start_persiste_api_process_id_en_el_job(self):
        """_call_api_start debe guardar el api_process_id devuelto por la API en el job."""
        job = OptimizationJob(id="job-1", status="running", api_process_id=None)
        self.mock_queue.get_status.return_value = job
        self.mock_api.start_optimization.return_value = "proc-xyz"

        self.service._call_api_start(
            "job-1", job.started_at, "/shared/in.mkv", "/shared/out.mkv", []
        )

        # El job debe tener api_process_id seteado
        updated_job = self.mock_queue.get_status.return_value
        assert updated_job.api_process_id == "proc-xyz"
        self.mock_queue.update_job.assert_called_with(updated_job)

    def test_call_api_start_error_pone_job_en_failed(self):
        """Si la API falla, el job pasa a estado failed con el mensaje de error."""
        job = OptimizationJob(id="job-1", status="running")
        self.mock_queue.get_status.return_value = job
        self.mock_api.start_optimization.side_effect = RuntimeError("API caída")

        self.service._call_api_start(
            "job-1", job.started_at, "/shared/in.mkv", "/shared/out.mkv", []
        )

        assert job.status == "failed"
        assert "API caída" in job.error_message
        self.mock_queue.update_job.assert_called_with(job)


class TestTorrentOptimizerServiceMonitorOptimization:
    def setup_method(self):
        self.mock_queue = MagicMock(spec=IOptimizationQueue)
        self.mock_api = MagicMock(spec=IOptimizerAPI)
        self.service = TorrentOptimizerService(
            queue=self.mock_queue,
            api=self.mock_api,
            transmission_client=None,
        )

    def test_monitor_espera_api_process_id_y_usa_get_status_con_el(self):
        """_monitor_optimization debe esperar a que haya api_process_id y usarlo en get_status."""
        job = OptimizationJob(id="job-1", api_process_id="proc-abc", status="started")
        self.mock_queue.get_status.return_value = job
        self.mock_api._base_url = "http://ffmpeg-api"
        self.mock_api._api_key = "key"
        self.mock_api._timeout = 5
        module = "adapters.outgoing.services.torrent_optimizer_service"

        with patch(f"{module}.time.sleep"), patch(
            f"{module}.FFmpegAPIClient"
        ) as monitor_client:
            monitor_client.return_value.get_status.return_value = {
                "status": "completed",
                "progress": 100.0,
            }
            self.service._monitor_optimization("job-1")

        # get_status debe llamarse con api_process_id, no con job_id
        monitor_client.return_value.get_status.assert_called_with("proc-abc")

    def test_monitor_no_hace_nothing_si_no_hay_api_process_id_despues_de_timeout(self):
        """Si nunca llega api_process_id, el monitor pone el job en error."""
        job = OptimizationJob(id="job-1", api_process_id=None, status="started")
        self.mock_queue.get_status.return_value = job
        self.mock_api.get_status.return_value = None

        # time.time se llama: en el bucle de espera, en logger.error, y en set_error
        times = iter([0.0, 61.0, 61.0, 61.0, 61.0])

        with patch(
            "adapters.outgoing.services.torrent_optimizer_service.time.sleep"
        ):
            with patch(
                "adapters.outgoing.services.torrent_optimizer_service.time.time",
                side_effect=lambda: next(times),
            ):
                self.service._monitor_optimization("job-1")

        assert job.status == "failed"
        assert "Timeout" in job.error_message
        self.mock_api.get_status.assert_not_called()

    def test_monitor_detecta_cancelado_y_detiene(self):
        """Si el job está cancelado, el monitor se detiene sin llamar a la API."""
        job = OptimizationJob(id="job-1", api_process_id="proc-abc", status="cancelled")
        self.mock_queue.get_status.return_value = job

        self.service._monitor_optimization("job-1")

        self.mock_api.get_status.assert_not_called()


class TestTorrentOptimizerServiceCancelOptimization:
    def setup_method(self):
        self.mock_queue = MagicMock(spec=IOptimizationQueue)
        self.mock_api = MagicMock(spec=IOptimizerAPI)
        self.service = TorrentOptimizerService(
            queue=self.mock_queue,
            api=self.mock_api,
            transmission_client=None,
        )

    def test_cancel_llama_a_api_cancel_si_hay_api_process_id(self):
        """cancel_optimization debe llamar a ffmpeg-api-prod cancel si el job tiene api_process_id."""
        job = OptimizationJob(id="job-1", status="running", api_process_id="proc-abc")
        self.mock_queue.get_status.return_value = job
        self.mock_api.cancel_optimization.return_value = True

        result = self.service.cancel_optimization("job-1")

        assert result is True
        assert job.status == "cancelled"
        self.mock_api.cancel_optimization.assert_called_with("proc-abc")

    def test_cancel_no_llama_api_si_no_hay_api_process_id(self):
        """Si no hay api_process_id, no se llama a la API de cancel."""
        job = OptimizationJob(id="job-1", status="running", api_process_id=None)
        self.mock_queue.get_status.return_value = job

        result = self.service.cancel_optimization("job-1")

        assert result is True
        assert job.status == "cancelled"
        self.mock_api.cancel_optimization.assert_not_called()
