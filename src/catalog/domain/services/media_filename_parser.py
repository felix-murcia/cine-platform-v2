"""Parser de nombres de archivo multimedia - Value Object de dominio.

Extrae metadatos estructurados (título, año, temporada, episodio, optimización)
de nombres de archivo siguiendo el estándar de Cine Platform V2.

Nombres de archivo soportados:

**Películas:**
- `Titulo-(Año)-optimized.ext` → {title: "Titulo", year: int, is_optimized: true}
- `Titulo-(Año).ext` → {title: "Titulo", year: int, is_optimized: false}
- `Titulo.ext` → {title: "Titulo", year: None, is_optimized: false}

**Episodios:**
- `Serie-SxxExx.ext` → {title: "Serie", season: int, episode: int, is_serie: true}
- `Serie - Titulo - SxxExx.ext` → extractera el título limpio

La lógica está diseñada para ser inmune a guiones dentro del título usando el patrón
`-(Año)` como delimitador claro para películas.
"""
import re
from dataclasses import dataclass, field
from typing import Optional, Tuple


@dataclass(frozen=True)
class MovieMetadata:
    """Metadatos extraídos de un nombre de archivo de película."""
    title: str
    year: Optional[int] = None
    is_optimized: bool = False


@dataclass(frozen=True)
class EpisodeMetadata:
    """Metadatos extraídos de un nombre de archivo de episodio."""
    serie_title: str
    season: int
    episode: int
    is_serie: bool = True


class MediaFilenameParser:
    """Parser de nombres de archivo multimedia.

    Extrae metadatos estructurados siguiendo el estándar V2. La lógica está
    diseñada para ser inmune a guiones dentro del título usando el patrón
    `-(Año)` como delimitador claro para películas.
    """

    # Patrón para películas: "Titulo-(Año)-optimized.ext" o "Titulo-(Año).ext"
    # El año debe estar entre paréntesis simples con 4 dígitos, precedido por "-"
    MOVIE_PATTERN = re.compile(
        r"^(?P<title>[\w\s]+?)"          # Título (palabras y espacios)
        r"\(\d{4}\)"                        # Año entre paréntesis
        r"(?:-optimized)?"                  # Sufijo opcional optimized
        r"(?P<ext>\.\w+)$",                 # Extensión
        re.IGNORECASE
    )

    @staticmethod
    def parse_movie(filename: str) -> MovieMetadata:
        """Extrae metadatos de un nombre de archivo de película.

        Ejemplos:
        - "Black-Mountain-Side-(2021)-optimized.mp4" → {title: "Black Mountain Side", year: 2021, is_optimized: true}
        - "Cold-Cross-(2025).mkv" → {title: "Cold Cross", year: 2025, is_optimized: false}
        - "The-Last-Gunfight-(2025)-optimized.mp4" → {title: "The Last Gunfight", year: 2025, is_optimized: true}

        Returns MovieMetadata con title limpio (guiones reemplazados por espacios,
        año extraído y bandera optimized.
        """
        # Caso simple: extraer año entre paréntesis
        year_match = re.search(r"\((\d{4})\)", filename)
        year = int(year_match.group(1)) if year_match else None
        
        # Caso con -optimized
        is_optimized = "-optimized" in filename
        
        # Extraer título: todo antes del paréntesis o antes de -optimized
        title_start = 0
        title_end = filename.find("(") if "(" in filename else filename.find("-optimized")
        if title_end == -1:
            title_end = filename.rfind("-optimized") if "-optimized" in filename else len(filename)
        
        # Quitar extensión primero
        title_raw = filename[title_start:title_end].strip()
        title_raw = re.sub(r"\.\w+$", "", title_raw).strip()
        # Reemplazar guiones, guiones bajos y puntos por espacios
        title = re.sub(r"[-_.]", " ", title_raw).strip()

        return MovieMetadata(title=title, year=year, is_optimized=is_optimized)

    @staticmethod
    def parse_episode(filename: str) -> Optional[EpisodeMetadata]:
        """Extrae metadatos de un nombre de archivo de episodio.

        Ejemplos:
        - "The-Strain-S04E01-serie.mkv" → {serie_title: "The Strain", season: 4, episode: 1}
        - "Altered-Carbon-S02E03.mkv" → {serie_title: "Altered Carbon", season: 2, episode: 3}

        Returns EpisodeMetadata o None si no coincide el patrón.
        """
        # Patrón simplificado: Serie-SxxEyy.ext
        match = re.search(r"([Ss])(\d{2})([Ee])(\d{2})", filename)
        if not match:
            return None

        season = int(match.group(2))
        episode = int(match.group(4))
        # El título es todo lo que hay antes de SxxEyy
        serie_title = re.sub(r"[Ss]\d{2}[Ee]\d{2}", "", filename).strip()
        # Quitar extensión si queda
        serie_title = re.sub(r"\.\w+$", "", serie_title).strip()
        # Quitar sufijo "serie" opcional
        serie_title = re.sub(r"[-_]\s*serie\s*$", "", serie_title, flags=re.I).strip()
        # Reemplazar guiones y guiones bajos por espacios
        serie_title = re.sub(r"[-_]", " ", serie_title).strip()
        
        return EpisodeMetadata(
            serie_title=serie_title,
            season=season,
            episode=episode,
            is_serie=True
        )

    @staticmethod
    def is_movie_file(filename: str) -> bool:
        """Verifica si el nombre coincide con patrón de película."""
        return bool(re.search(r"\(\d{4}\)", filename))  # Cualquier nombre con año entre paréntesis

    @staticmethod
    def is_episode_file(filename: str) -> bool:
        """Verifica si el nombre coincide con patrón de episodio."""
        return bool(re.search(r"[Ss]\d{2}[Ee]\d{2}", filename))