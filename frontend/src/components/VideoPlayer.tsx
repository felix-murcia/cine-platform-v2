"use client"

import { useEffect, useRef, useCallback, useState } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { CastButton } from './CastButton'
import { CastModal } from './CastModal'
import { LikeButton } from './LikeButton'
import { WatchlistButton } from './WatchlistButton'
import { SubtitleSync } from './SubtitleSync'

type MediaType = 'movie' | 'serie' | 'episode'

interface VideoPlayerProps {
  streamUrl: string
  poster?: string | null
  imdb_id?: string | null
  mediaId?: string
  mediaType?: MediaType
  initialTime?: number
  title?: string
}

/** Construye la URL del póster: si es una URL externa (IMDb), se sirve vía proxy del backend. */
function posterSrc(poster?: string | null, imdb_id?: string | null): string {
  if (!poster) return "/images/default.avif";
  if (poster.startsWith("data:") || poster.startsWith("/")) return poster;
  if (imdb_id && poster.startsWith("http")) {
    return `/api/v1/poster/${imdb_id}`;
  }
  return poster;
}

export function VideoPlayer({
  streamUrl,
  poster,
  imdb_id,
  mediaId,
  mediaType = 'movie',
  initialTime,
  title,
}: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const trackRef = useRef<HTMLTrackElement | null>(null)
  const subtitleDelayRef = useRef(0)
  const user = useAuthStore((state) => state.user)
  const userId = user?.id || null
  const durationRef = useRef(0)
  const pendingPositionRef = useRef(0)
  const lastSaveRef = useRef(0)
  const saveTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const isCompletedRef = useRef(false)
  const [castModalOpen, setCastModalOpen] = useState(false)

  const openCastModal = () => setCastModalOpen(true)
  const closeCastModal = () => setCastModalOpen(false)

  const flushProgress = useCallback(async () => {
    if (!userId || !mediaId) return
    const position = pendingPositionRef.current
    const now = Date.now()
    if (now - lastSaveRef.current < 3000 && position === 0) return
    lastSaveRef.current = now

    try {
      await apiClient.post('/player/progress', {
        media_type: mediaType,
        media_id: mediaId,
        position: Math.floor(position),
        duration: Math.floor(durationRef.current),
        is_completed: isCompletedRef.current,
        watch_count: 1,
      })
    } catch (err) {
      console.error('Error guardando progreso de reproducción:', err)
    }
  }, [userId, mediaId, mediaType])

  const scheduleSave = useCallback(() => {
    if (saveTimeoutRef.current) clearTimeout(saveTimeoutRef.current)
    saveTimeoutRef.current = setTimeout(() => {
      saveTimeoutRef.current = null
      void flushProgress()
    }, 3000)
  }, [flushProgress])

  const handleLoadedMetadata = useCallback(() => {
    const video = videoRef.current
    if (video) {
      durationRef.current = video.duration
      if (initialTime && initialTime > 0 && !isCompletedRef.current) {
        video.currentTime = initialTime
      }
    }
  }, [initialTime])

  const handleTimeUpdate = useCallback(() => {
    const video = videoRef.current
    if (!video) return
    pendingPositionRef.current = video.currentTime
    durationRef.current = video.duration || durationRef.current
    scheduleSave()
  }, [scheduleSave])

  const handlePause = useCallback(() => {
    void flushProgress()
  }, [flushProgress])

  const handleEnded = useCallback(() => {
    isCompletedRef.current = true
    void flushProgress()
  }, [flushProgress])

  /** Extrae el token firmado del stream_url para usarlo en subtítulos. */
  function extractToken(url: string): string | null {
    try {
      return new URL(url, 'http://localhost').searchParams.get('token')
    } catch {
      return null
    }
  }

  const token = extractToken(streamUrl)
  const subtitlesUrl = mediaId
    ? `/api/v1/stream/${mediaType}/${mediaId}/subtitles?lang=es&token=${token || ''}`
    : ''

  /**
   * Sincronización nativa de subtítulos (patrón legacy: ±0.5s).
   * Desplaza los VTTCue del track de subtítulos activo (startTime/endTime).
   * Si los cues aún no están cargados (CORS), se aplica el delay acumulado
   * cuando el track dispare 'load'.
   */
  const shiftSubtitles = (step: number) => {
    const video = videoRef.current
    if (!video || !video.textTracks) return
    let activeTrack: TextTrack | null = null
    for (let i = 0; i < video.textTracks.length; i++) {
      if (video.textTracks[i].kind === "subtitles") {
        activeTrack = video.textTracks[i]
        break
      }
    }
    if (!activeTrack) return

    subtitleDelayRef.current += step

    const shiftCues = (targetTrack: TextTrack, ds: number) => {
      if (!targetTrack.cues) return
      for (let j = 0; j < targetTrack.cues.length; j++) {
        const cue = targetTrack.cues[j]
        cue.startTime += ds
        cue.endTime += ds
      }
    }

    if (activeTrack.cues && activeTrack.cues.length > 0) {
      shiftCues(activeTrack, step)
    } else {
      const domTrack = trackRef.current
      if (
        domTrack &&
        domTrack.readyState !== 2 &&
        !domTrack.dataset.shiftInitialized
      ) {
        domTrack.dataset.shiftInitialized = "true"
        domTrack.addEventListener(
          "load",
          () => {
            shiftCues(activeTrack, subtitleDelayRef.current)
          },
          { once: true }
        )
      }
    }

    if (video) video.dataset.subtitleDelay = String(subtitleDelayRef.current)
  }

  // Insertar el <track> de subtítulos al video (patrón legacy)
  useEffect(() => {
    const video = videoRef.current
    if (!video || !mediaId || !token) return
    const existing = video.querySelector('track[kind="subtitles"]')
    if (existing) return
    const track = document.createElement('track')
    track.kind = 'subtitles'
    track.src = subtitlesUrl
    track.srclang = 'es'
    track.label = 'Español'
    trackRef.current = track
    video.appendChild(track)
    return () => {
      if (track.parentNode === video) video.removeChild(track)
      trackRef.current = null
    }
  }, [streamUrl, mediaId, token, subtitlesUrl])

  /**
   * Auto-sync de subtítulos: al montar el reproductor con un medio y un token
   * válido, fuerza la descarga y sincronización automática del .vtt en el
   * backend para que el track lo sirva ya sincronizado.
   */
  useEffect(() => {
    if (!mediaId || !token) return

    const syncSubtitles = async () => {
      try {
        await apiClient.post(
          `/stream/${mediaType}/${mediaId}/subtitles/auto-sync?lang=es&token=${token}`
        )
      } catch (err) {
        // El auto-sync es una mejora de experiencia; no bloquea la reproducción
        // si falla (el track seguirá intentando cargar el VTT normalmente).
        console.warn('Auto-sync de subtítulos no disponible:', err)
      }
    }

    void syncSubtitles()
  }, [mediaId, mediaType, token])

  // Activar automáticamente el track de subtítulos al cargar (patrón legacy:
  // "añadir/insertar subtítulos automáticamente").
  useEffect(() => {
    const video = videoRef.current
    if (!video) return
    const activate = () => {
      const tracks = Array.from(video.textTracks || [])
      const subTrack = tracks.find((t) => t.kind === "subtitles")
      if (subTrack && subTrack.mode === "disabled") {
        subTrack.mode = "showing"
      }
    }
    // El track se carga de forma asíncrona; vigilar su llegada
    video.addEventListener("load", activate)
    const tt = video.textTracks
    if (tt && typeof tt.addEventListener === "function") {
      tt.addEventListener("addtrack", activate)
    }
    // También intentar activar inmediatamente (por si ya hay tracks)
    activate()
    return () => {
      video.removeEventListener("load", activate)
      const tt2 = video.textTracks
      if (tt2 && typeof tt2.removeEventListener === "function") {
        tt2.removeEventListener("addtrack", activate)
      }
    }
  }, [videoRef])

  useEffect(() => {
    return () => {
      if (saveTimeoutRef.current) {
        clearTimeout(saveTimeoutRef.current)
        saveTimeoutRef.current = null
      }
    }
  }, [])

  return (
    <div className="video-wrapper" data-testid="video-wrapper">
      <video
        ref={videoRef}
        data-testid="video-player"
        preload="metadata"
        poster={posterSrc(poster, imdb_id) || undefined}
        controls
        crossOrigin="anonymous"
        playsInline
        className="w-full block"
        style={{ aspectRatio: '16 / 9' }}
        onLoadedMetadata={handleLoadedMetadata}
        onTimeUpdate={handleTimeUpdate}
        onPause={handlePause}
        onEnded={handleEnded}
      >
        <source src={streamUrl} type="video/mp4" />
        Tu navegador no soporta la reproducción de video.
      </video>

      {/* Barra de controles superpuesta en el pie del video (estilo legacy) */}
      <div className="video-controls">
        {mediaId && (
          <>
            <CastButton onCast={openCastModal} />
            <LikeButton mediaId={mediaId} />
            <WatchlistButton mediaId={mediaId} mediaType={mediaType} />
          </>
        )}
        <div className="video-controls-spacer" />
        <SubtitleSync videoRef={videoRef} onShift={shiftSubtitles} />
      </div>

      {castModalOpen && (
        <CastModal
          isOpen={castModalOpen}
          onClose={closeCastModal}
          movieTitle={title}
          posterUrl={posterSrc(poster, imdb_id)}
          streamUrl={streamUrl}
        />
      )}
    </div>
  )
}
