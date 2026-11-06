"""Tests TDD - OpenSubtitlesAdapter (adaptador de salida para subtítulos de OpenSubtitles)."""
from unittest.mock import patch, MagicMock

from adapters.outgoing.services.subtitles.opensubtitles_adapter import (
    OpenSubtitlesAdapter,
)


class TestOpenSubtitlesAdapter:
    """OpenSubtitlesAdapter - descarga subtítulos de OpenSubtitles API."""

    def test_get_or_extract_sin_api_key_devuelve_none(self):
        """RED: sin OPENSUBTITLES_API_KEY, get_or_extract devuelve None."""
        adapter = OpenSubtitlesAdapter(api_key="")
        result = adapter.get_or_extract("/media/movie.mkv", "es", "/tmp/cache")
        assert result is None

    def test_get_or_extract_devuelve_cache_si_existe(self):
        """RED: si el VTT ya está en caché, devuelve esa ruta sin llamar a la API."""
        import os
        import hashlib

        adapter = OpenSubtitlesAdapter(api_key="test-key")
        cache_dir = "/tmp/cineplatform/subtitles"
        expected_key = hashlib.md5(b"/media/movie.mkv").hexdigest()[:12]
        vtt_path = os.path.join(cache_dir, f"sub_{expected_key}_es.vtt")

        with patch("os.path.exists", return_value=True):
            with patch.object(adapter, "_get_movie_info", return_value=(None, None, None)):
                result = adapter.get_or_extract("/media/movie.mkv", "es", cache_dir)

        assert result == vtt_path

    def test_search_subtitles_devuelve_file_id(self):
        """RED: _search_subtitles devuelve el file_id del mejor resultado."""
        adapter = OpenSubtitlesAdapter(api_key="test-key")

        resp_json = {
            "data": [
                {
                    "attributes": {
                        "language": "es-ES",
                        "download_count": 100,
                        "files": [{"file_id": 12345}],
                    }
                },
                {
                    "attributes": {
                        "language": "en",
                        "download_count": 500,
                        "files": [{"file_id": 67890}],
                    }
                },
            ]
        }

        with patch("requests.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = resp_json
            mock_get.return_value = mock_resp

            file_id = adapter._search_subtitles(None, "Dune", 2021, "es")

        assert file_id == 12345
        # Verifica que se pidió por idiomas españoles y título
        called_url = mock_get.call_args[0][0]
        assert "languages=es-ES,es,spa" in called_url
        assert "query=Dune" in called_url

    def test_get_download_url_devuelve_link(self):
        """RED: _get_download_url devuelve el link de descarga."""
        adapter = OpenSubtitlesAdapter(api_key="test-key")

        with patch("requests.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {"link": "https://example.com/sub.vtt"}
            mock_post.return_value = mock_resp

            url = adapter._get_download_url(12345)

        assert url == "https://example.com/sub.vtt"

    def test_download_and_convert_guarda_vtt(self):
        """RED: _download_and_convert guarda el contenido como VTT en disco."""
        import os
        import tempfile

        adapter = OpenSubtitlesAdapter(api_key="test-key")
        fd, vtt_path = tempfile.mkstemp(suffix=".vtt")
        os.close(fd)

        srt_content = "1\n00:00:01,000 --> 00:00:05,000\nHola mundo\n\n"

        with patch("requests.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.content = srt_content.encode("utf-8")
            mock_get.return_value = mock_resp

            success = adapter._download_and_convert("https://example.com/sub.srt", vtt_path)

        assert success is True
        with open(vtt_path, "r", encoding="utf-8") as f:
            content = f.read()
        assert content.startswith("WEBVTT")
        assert "Hola mundo" in content
        os.unlink(vtt_path)

    def test_srt_to_vtt_anade_cabecera_y_cambia_comas(self):
        """RED: _srt_to_vtt añade cabecera WEBVTT y cambia comas por puntos en los timestamps."""
        adapter = OpenSubtitlesAdapter(api_key="test-key")
        srt = "1\n00:00:01,000 --> 00:00:05,000\nHola mundo\n\n"
        vtt = adapter._srt_to_vtt(srt)
        assert vtt.startswith("WEBVTT")
        assert "00:00:01.000 --> 00:00:05.000" in vtt
        assert "Hola mundo" in vtt

    def test_get_or_extract_usa_metadatos_proporcionados(self):
        """RED: si se proveen imdb_id/title/año, se usan en la búsqueda en lugar de extraer del filename."""
        adapter = OpenSubtitlesAdapter(api_key="test-key")

        # Caché vacía para forzar llamada a API
        with patch("os.path.exists", return_value=False):
            with patch.object(adapter, "_search_subtitles", return_value=12345) as mock_search:
                with patch.object(adapter, "_get_download_url", return_value="https://example.com/sub.vtt"):
                    with patch.object(adapter, "_download_and_convert", return_value=True):
                        result = adapter.get_or_extract(
                            "/media/movies/the_burrowers.mkv",
                            "es",
                            "/tmp/cache",
                            imdb_id="tt1234567",
                            title="The Burrowers",
                            year=2008,
                        )

        # Debe haberse llamado _search_subtitles con los metadatos proporcionados,
        # no con los extraídos del filename
        mock_search.assert_called_once_with("tt1234567", "The Burrowers", 2008, "es")
        assert result is not None

    def test_get_or_extract_fallback_a_filename_sin_metadatos(self):
        """RED: sin metadatos proporcionados, devuelve None (no hay fallback al filename)."""
        adapter = OpenSubtitlesAdapter(api_key="test-key")

        # Sin imdb_id ni title: no se debe intentar búsqueda por filename
        result = adapter.get_or_extract(
            "/media/movies/some_movie.mkv", "es", "/tmp/cache"
        )

        assert result is None

    def test_get_or_extract_con_imdb_id_busca_por_imdb(self):
        """RED: con imdb_id se busca directamente por IMDB en OpenSubtitles."""
        adapter = OpenSubtitlesAdapter(api_key="test-key")

        with patch("os.path.exists", return_value=False):
            with patch.object(adapter, "_search_subtitles", return_value=12345) as mock_search:
                with patch.object(adapter, "_get_download_url", return_value="https://example.com/sub.vtt"):
                    with patch.object(adapter, "_download_and_convert", return_value=True):
                        result = adapter.get_or_extract(
                            "/media/movies/the_burrowers.mkv",
                            "es",
                            "/tmp/cache",
                            imdb_id="tt1234567",
                            title="The Burrowers",
                            year=2008,
                        )

        mock_search.assert_called_once_with("tt1234567", "The Burrowers", 2008, "es")
        assert result is not None

    def test_get_or_extract_con_titulo_sin_imdb_busca_por_titulo(self):
        """RED: con título pero sin imdb_id se busca por título."""
        adapter = OpenSubtitlesAdapter(api_key="test-key")

        with patch("os.path.exists", return_value=False):
            with patch.object(adapter, "_search_subtitles", return_value=12345) as mock_search:
                with patch.object(adapter, "_get_download_url", return_value="https://example.com/sub.vtt"):
                    with patch.object(adapter, "_download_and_convert", return_value=True):
                        result = adapter.get_or_extract(
                            "/media/movies/the_burrowers.mkv",
                            "es",
                            "/tmp/cache",
                            imdb_id=None,
                            title="The Burrowers",
                            year=2008,
                        )

        mock_search.assert_called_once_with(None, "The Burrowers", 2008, "es")
        assert result is not None
