"""Rutas de API v1 - Cast (Enviar a TV): DLNA/UPnP y Chromecast."""

from fastapi import APIRouter, Depends

from src.bootstrap.container import (
    chromecast_devices,
    chromecast_player,
    dlna_devices,
    dlna_renderer,
)
from src.player.adapters.incoming.schemas import (
    ChromecastPlayRequest,
    ChromecastStopRequest,
    DlnaPlayRequest,
    DlnaStopRequest,
)
from src.player.application.use_cases.casting import (
    PlayOnChromecastUseCase,
    PlayOnDlnaUseCase,
    StopChromecastUseCase,
    StopDlnaUseCase,
)
from src.shared.adapters.incoming.auth_deps import get_current_user, require_csrf
from src.shared.config import CAST_PUBLIC_BASE_URL

router = APIRouter(
    prefix="/cast",
    tags=["cast"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


@router.get("/devices", summary="Descubre dispositivos DLNA/UPnP en la red")
def get_devices(refresh: bool = False):
    return {"devices": dlna_devices().list(refresh)}


@router.post("/play", summary="Envía la reproducción a un dispositivo DLNA")
def play_on_device(payload: DlnaPlayRequest):
    PlayOnDlnaUseCase(dlna_devices(), dlna_renderer(), CAST_PUBLIC_BASE_URL).execute(
        payload.av_control_url, payload.stream_url, payload.title
    )
    return {"success": True}


@router.get("/chromecast/devices", summary="Descubre Chromecasts en la red")
def get_chromecast_devices(refresh: bool = False):
    return {"devices": chromecast_devices().list(refresh)}


@router.post("/chromecast/play", summary="Envía la reproducción a un Chromecast")
def chromecast_play(payload: ChromecastPlayRequest):
    active = PlayOnChromecastUseCase(
        chromecast_devices(), chromecast_player(), CAST_PUBLIC_BASE_URL
    ).execute(payload.host, payload.port, payload.stream_url, payload.title)
    return {"success": True, "session_active": active}


@router.post("/stop", summary="Detiene la reproducción en un dispositivo DLNA")
def stop_on_device(payload: DlnaStopRequest):
    StopDlnaUseCase(dlna_devices(), dlna_renderer()).execute(payload.av_control_url)
    return {"success": True}


@router.post("/chromecast/stop", summary="Detiene la reproducción en un Chromecast")
def chromecast_stop(payload: ChromecastStopRequest):
    StopChromecastUseCase(chromecast_devices(), chromecast_player()).execute(
        payload.host, payload.port
    )
    return {"success": True}
