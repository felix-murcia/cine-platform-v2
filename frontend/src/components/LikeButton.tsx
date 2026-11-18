"use client"

import { useFavoriteStatus } from "@/hooks/useFavoriteStatus"
import { HeartIcon } from "@/lib/icons"
import { apiClient } from "@/lib/api"

interface LikeButtonProps {
  mediaId: string
  mediaType?: "movie" | "serie" | "episode"
}

/** Botón "Me gusta" estilo legacy (like-btn) dentro de la barra del reproductor.
 *
 * El estado se sincroniza con el servidor al montar (GET /favorites/me/{type}/{id}),
 * así que al volver a entrar el botón refleja el estado real de BBDD y permite
 * desactivar el like sin recibir 409.
 */
export function LikeButton({ mediaId, mediaType = "movie" }: LikeButtonProps) {
  const { isFavorite, busy, toggleFavorite, isLoaded } = useFavoriteStatus(
    mediaId,
    mediaType,
  )

  return (
    <button
      className={`play-ctrl-btn like-btn${isFavorite ? ' liked' : ''}${busy ? ' loading' : ''}`}
      onClick={toggleFavorite}
      disabled={busy || !isLoaded}
    >
      <span className="play-like-icon">
        <HeartIcon filled={isFavorite} width={15} height={15} />
      </span>
      <span className="like-text">{isFavorite ? 'Te gusta' : 'Me gusta'}</span>
    </button>
  )
}
