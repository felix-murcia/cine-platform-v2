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

/** Construye la URL del póster para el atributo poster del <video>.
 *  - Data URLs (AVIF embebido) -> endpoint /poster del backend por mediaId
 *  - Rutas locales (/images/...) -> directas
 *  - URLs externas IMDb -> proxy via imdb_id
 *  - Sin póster -> default
 */
function getVideoPosterUrl(poster?: string | null, imdb_id?: string | null, mediaId?: string): string {
  if (!poster) return "/images/default.avif";
  if (poster.startsWith("data:")) {
    if (mediaId) return `/api/v1/catalog/movies/${mediaId}/poster`;
    return "/images/default.avif";
  }
  if (poster.startsWith("/")) return poster;
  if (imdb_id && poster.startsWith("http")) {
    return `/api/v1/poster/${imdb_id}`;
  }
  return poster;
}

/** Construye la URL del póster para el modal de Cast.
 *  Mismo lógica que getVideoPosterUrl.
 */
function getCastPosterUrl(poster?: string | null, imdb_id?: string | null, mediaId?: string): string {
  return getVideoPosterUrl(poster, imdb_id, mediaId);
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
  const subtitleDelayRef = useRef(0)
  const user = useAuthStore((state) => state.user)
  const userId = user?.id || null
  const durationRef = useRef(0)
  const pendingPositionRef = useRef(0)
  const lastSaveRef = useRef(0)
  const saveTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const isCompletedRef = useRef(false)
  const [castModalOpen, setCastModalOpen] = useState(false)
  const [trackVersion, setTrackVersion] = useState(0)
  const [syncing, setSyncing] = useState(false)
  const videoWrapperRef = useRef<HTMLDivElement>(null)
  const lastTapRef = useRef(0)
  const touchIgnoreRef = useRef(false)
  const [seekFeedback, setSeekFeedback] = useState<{ text: string } | null>(null)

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

  /** Doble toque en el vídeo: izquierda retrocede 5s, derecha avanza 15s.
   *  Solo previene default en doble toque real para no bloquear controles nativos. */
  const handleTouchEnd = useCallback(
    (e: React.TouchEvent<HTMLDivElement>) => {
      const video = videoRef.current
      if (!video) return

      const rect = video.getBoundingClientRect()
      const touch = e.changedTouches[0]
      const isLeft = touch.clientX < rect.left + rect.width / 2

      const now = Date.now()
      const isDouble = now - lastTapRef.current < 400
      lastTapRef.current = now

      if (!isDouble) return

      // Solo en doble toque confirmado: prevenir default y buscar
      e.preventDefault()
      e.stopPropagation()
      touchIgnoreRef.current = true
      setTimeout(() => {
        touchIgnoreRef.current = false
      }, 700)

      if (isLeft) {
        video.currentTime = Math.max(0, video.currentTime - 5)
        setSeekFeedback({ text: '-5s' })
      } else {
        video.currentTime = Math.min(video.duration, video.currentTime + 15)
        setSeekFeedback({ text: '+15s' })
      }
    },
    []
  )

  /** Ignora el click nativo que sigue a un touchend en móvil para evitar salto doble. */
  const handleClick = useCallback(
    (e: React.MouseEvent<HTMLDivElement>) => {
      if (touchIgnoreRef.current) {
        e.preventDefault()
        e.stopPropagation()
        return
      }
      // Toque simple: el reproductor nativo actúa (play/pause).
    },
    []
  )

  /** Extrae el token firmado del stream_url para usarlo en subtítulos. */
  function extractToken(url: string): string | null {
    try {
      return new URL(url, 'http://localhost').searchParams.get('token')
    } catch {
      return null
    }
  }

  const token = extractToken(streamUrl)

  /** URL del track de subtítulos con cache-buster (cb=0 = VTT normal, cb>0 = VTT sincronizado tras auto-sync). */
  const subtitlesUrl = mediaId && token
    ? `/api/v1/stream/${mediaType}/${mediaId}/subtitles?lang=es&token=${token}&cb=${trackVersion}`
    : ''

  /**
   * Sincronización nativa de subtítulos (patrón legacy: ±0.5s).
   * Desplaza los VTTCue del track de subtítulos activo (startTime/endTime).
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
    }

    if (video) video.dataset.subtitleDelay = String(subtitleDelayRef.current)
  }

  /**
   * Auto-sync de subtítulos: al montar el reproductor con un medio y un token
   * válido, fuerza la descarga y sincronización automática del .vtt en el
   * backend para que el track lo sirva ya sincronizado.
   * No monta el <track> hasta que termine, evitando la race condition con
   * el VTT viejo.
   */
  useEffect(() => {
    if (!mediaId || !token) return

    const syncSubtitles = async () => {
      setSyncing(true)
      try {
        await apiClient.post(
          `/stream/${mediaType}/${mediaId}/subtitles/auto-sync?lang=es&token=${token}`
        )
        setTrackVersion(v => v + 1)
      } catch (err) {
        // El auto-sync es una mejora de experiencia; no bloquea la reproducción
        console.warn('Auto-sync de subtítulos no disponible:', err)
      } finally {
        setSyncing(false)
      }
    }

    void syncSubtitles()
  }, [mediaId, mediaType, token])

  useEffect(() => {
    return () => {
      if (saveTimeoutRef.current) {
        clearTimeout(saveTimeoutRef.current)
        saveTimeoutRef.current = null
      }
    }
  }, [])

  useEffect(() => {
    if (!seekFeedback) return
    const timer = setTimeout(() => setSeekFeedback(null), 500)
    return () => clearTimeout(timer)
  }, [seekFeedback])

  return (
    <div
      ref={videoWrapperRef}
      className="video-wrapper"
      data-testid="video-wrapper"
      onTouchEnd={handleTouchEnd}
      onClick={handleClick}
    >
      <video
        ref={videoRef}
        data-testid="video-player"
        preload="metadata"
        poster={getVideoPosterUrl(poster, imdb_id, mediaId) || undefined}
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
        {subtitlesUrl && (
          <track
            kind="subtitles"
            src={subtitlesUrl}
            srcLang="es"
            label="Español"
          />
        )}
        Tu navegador no soporta la reproducción de video.
      </video>

      {seekFeedback && (
        <div
          data-testid="seek-feedback"
          className="absolute inset-0 flex items-center justify-center pointer-events-none z-50"
        >
          <span className="bg-black/80 text-white px-3 py-1 rounded text-sm font-bold">
            {seekFeedback.text}
          </span>
        </div>
      )}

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
          posterUrl={getCastPosterUrl(poster, imdb_id, mediaId)}
          streamUrl={streamUrl}
        />
      )}
    </div>
  )
}
