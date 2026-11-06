"""Tests TDD para US-007: Ver ficha de contenido"""
import pytest
from unittest.mock import AsyncMock

from src.catalog.application.use_cases.get_movie_detail import GetMovieDetailUseCase
from src.catalog.domain.models import Movie
from src.shared.exceptions import NotFoundException


class FakeMovieReader:
    def __init__(self, movie):
        self._movie = movie
        self.calls = []

    def get_by_id(self, movie_id):
        self.calls.append(movie_id)
        return self._movie


class FakeMovieWriter:
    def __init__(self):
        self.updated = None

    def update(self, movie: Movie) -> Movie:
        self.updated = movie
        return movie


class FakeMetadataProvider:
    def __init__(self, metadata=None):
        self.metadata = metadata
        self.calls = []

    async def fetch_metadata(self, title, imdb_id=None, media_type=None):
        self.calls.append((title, imdb_id, media_type))
        return self.metadata


class TestUS007MovieDetail:
    """US-007 - Ver ficha de contenido"""

    @pytest.mark.asyncio
    async def test_returns_movie_metadata(self):
        """La ficha debe incluir los metadatos de la película"""
        movie = Movie(
            id=None,
            title="Inception",
            year=2010,
            plot="Un ladrón que roba secretos",
            genre="Sci-Fi",
            director="Christopher Nolan",
            imdb_rating=8.8,
        )
        use_case = GetMovieDetailUseCase(
            FakeMovieReader(movie), FakeMovieWriter(), FakeMetadataProvider(None)
        )

        result = await use_case.execute("movie-1")

        assert result.title == "Inception"
        assert result.plot == "Un ladrón que roba secretos"
        assert result.imdb_rating == 8.8

    @pytest.mark.asyncio
    async def test_returns_associated_images(self):
        """La ficha debe conservar las imágenes asociadas"""
        movie = Movie(
            title="Dune",
            poster="https://img/dune-poster.jpg",
            thumbnail="https://img/dune-thumb.jpg",
        )
        use_case = GetMovieDetailUseCase(
            FakeMovieReader(movie), FakeMovieWriter(), FakeMetadataProvider(None)
        )

        result = await use_case.execute("movie-2")

        assert result.poster == "https://img/dune-poster.jpg"
        assert result.thumbnail == "https://img/dune-thumb.jpg"

    @pytest.mark.asyncio
    async def test_raises_not_found_for_unknown_movie(self):
        """Película inexistente debe producir NotFoundException"""
        use_case = GetMovieDetailUseCase(
            FakeMovieReader(None), FakeMovieWriter(), FakeMetadataProvider(None)
        )

        with pytest.raises(NotFoundException):
            await use_case.execute("missing")

    @pytest.mark.asyncio
    async def test_rejects_blank_id(self):
        """Un identificador vacío no es consultable"""
        reader = FakeMovieReader(None)
        use_case = GetMovieDetailUseCase(
            reader, FakeMovieWriter(), FakeMetadataProvider(None)
        )

        with pytest.raises(ValueError):
            await use_case.execute("   ")

        assert reader.calls == []

    @pytest.mark.asyncio
    async def test_enriches_from_imdb_when_plot_none_and_has_imdb_id(self):
        """Sin plot y con imdb_id: enriquece desde IMDb, guarda y devuelve sinopsis"""
        movie = Movie(
            title="The Burrowers",
            year=2008,
            imdb_id="tt1234567",
            plot=None,
            genre=None,
            director=None,
            actors=None,
            imdb_rating=None,
            runtime=None,
        )
        writer = FakeMovieWriter()
        provider = FakeMetadataProvider(
            {
                "Plot": "Una búsqueda desesperada en el salvaje oeste.",
                "Genre": "Western, Terror",
                "Director": "J.T. Petty",
                "Actors": "Clancy Brown, Zach McGowan",
                "imdbRating": "6.1",
                "Runtime": "98 min",
            }
        )
        use_case = GetMovieDetailUseCase(
            FakeMovieReader(movie), writer, provider
        )

        result = await use_case.execute("movie-3")

        assert result.plot == "Una búsqueda desesperada en el salvaje oeste."
        assert result.genre == "Western, Terror"
        assert result.director == "J.T. Petty"
        assert result.actors == "Clancy Brown, Zach McGowan"
        assert result.imdb_rating == 6.1
        assert result.runtime == 98
        assert result.metadata_source == "imdb"
        assert writer.updated is result
        assert provider.calls == [("The Burrowers", "tt1234567", "movie")]

    @pytest.mark.asyncio
    async def test_does_not_enrich_when_plot_present(self):
        """Ya tiene plot: no llama a IMDb"""
        movie = Movie(
            title="Ya tiene sinopsis",
            imdb_id="tt999",
            plot="Sinopsis local ya existe.",
        )
        provider = FakeMetadataProvider({"Plot": "Debería ignorarse"})
        use_case = GetMovieDetailUseCase(
            FakeMovieReader(movie), FakeMovieWriter(), provider
        )

        result = await use_case.execute("movie-4")

        assert result.plot == "Sinopsis local ya existe."
        assert provider.calls == []

    @pytest.mark.asyncio
    async def test_does_not_enrich_when_no_imdb_id(self):
        """Sin imdb_id: no llama a IMDb"""
        movie = Movie(title="Sin imdb", plot=None)
        provider = FakeMetadataProvider({"Plot": "No se debería usar"})
        use_case = GetMovieDetailUseCase(
            FakeMovieReader(movie), FakeMovieWriter(), provider
        )

        result = await use_case.execute("movie-5")

        assert result.plot is None
        assert provider.calls == []

    @pytest.mark.asyncio
    async def test_returns_local_when_imdb_returns_none(self):
        """IMDb devuelve None: devuelve película local sin enriquecer"""
        movie = Movie(title="Sin imdb valido", imdb_id="tt0000000", plot=None)
        writer = FakeMovieWriter()
        provider = FakeMetadataProvider(None)
        use_case = GetMovieDetailUseCase(
            FakeMovieReader(movie), writer, provider
        )

        result = await use_case.execute("movie-6")

        assert result.plot is None
        assert result.metadata_source == "local"
        assert writer.updated is None

    @pytest.mark.asyncio
    async def test_does_not_mark_imdb_when_imdb_has_no_plot(self):
        """IMDb responde pero sin plot (N/A): se deja local, no se guarda"""
        movie = Movie(title="Sin sinopsis en IMDb", imdb_id="tt0000001", plot=None)
        writer = FakeMovieWriter()
        provider = FakeMetadataProvider({"Plot": "N/A"})
        use_case = GetMovieDetailUseCase(
            FakeMovieReader(movie), writer, provider
        )

        result = await use_case.execute("movie-7")

        assert result.plot is None
        assert result.metadata_source == "local"
        assert writer.updated is None

    @pytest.mark.asyncio
    async def test_movie_reports_player_access(self):
        """La ficha debe indicar si hay acceso directo al reproductor"""
        playable = Movie(title="X", path="/media/x.mkv")
        not_playable = Movie(title="Y")

        assert playable.is_playable() is True
        assert not_playable.is_playable() is False
