"""El perfil de color de una imagen de imprenta no se arrastra al póster."""

import io

from PIL import Image

from src.catalog.adapters.outgoing.poster_service import PosterServiceAdapter

_PROFILE = b"p" * 5000


def _jpeg(mode: str) -> bytes:
    buffer = io.BytesIO()
    Image.new(mode, (40, 60)).save(buffer, format="JPEG", icc_profile=_PROFILE)
    return buffer.getvalue()


def _profile_of(avif: bytes) -> bytes | None:
    with Image.open(io.BytesIO(avif)) as image:
        return image.info.get("icc_profile")


def test_descarta_el_perfil_cmyk():
    assert not _profile_of(PosterServiceAdapter()._to_avif(_jpeg("CMYK")))


def test_conserva_el_perfil_de_una_imagen_rgb():
    assert _profile_of(PosterServiceAdapter()._to_avif(_jpeg("RGB"))) == _PROFILE
