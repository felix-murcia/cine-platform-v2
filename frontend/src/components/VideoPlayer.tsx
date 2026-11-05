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
  /** Ref externo para sincronizacion de subtitulos (subtitle sync). */
  videoRef?: React.RefObject<HTMLVideoElement>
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
  videoRef: externalVideoRef,
}: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const videoElementRef = externalVideoRef ?? videoRef
  // Suscripcion al store: la sesion puede rehidratarse despues del montaje.
  const user = useAuthStore((state) => state.user)
  const userId = user?.id || null
  const durationRef = useRef(0)
  const pendingPositionRef = useRef(0)
  const lastSaveRef = useRef(0)
  const saveTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const isCompletedRef = useRef(false)
  const mountedRef = useRef(false)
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
      // user_id se toma de la sesion en el backend (ADR-016); enviarlo da 400.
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
      // Restaurar posición guardada (continuar viendo) si corresponde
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

  // Limpiar timeouts al desmontar
  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
      if (saveTimeoutRef.current) {
        clearTimeout(saveTimeoutRef.current)
        saveTimeoutRef.current = null
      }
    }
  }, [])

  return (
    <div className="bg-black w-full aspect-video flex items-center justify-center rounded-lg overflow-hidden">
      <video
        ref={videoElementRef}
        data-testid="video-player"
        preload="none"
        poster={posterSrc(poster, imdb_id) || undefined}
        controls
        className="w-full h-full"
        onLoadedMetadata={handleLoadedMetadata}
        onTimeUpdate={handleTimeUpdate}
        onPause={handlePause}
        onEnded={handleEnded}
      >
        <source src={streamUrl} type="video/mp4" />
        Tu navegador no soporta la reproducción de video.
      </video>
      {mediaId && (
        <div className="play-buttons">
          <LikeButton mediaId={mediaId} />
          <WatchlistButton mediaId={mediaId} />
          <CastButton onCast={openCastModal} />
        </div>
      )}
      <SubtitleSync videoRef={videoElementRef} />
      {castModalOpen && <CastModal isOpen={castModalOpen} onClose={closeCastModal} />}
    </div>
  )
}
