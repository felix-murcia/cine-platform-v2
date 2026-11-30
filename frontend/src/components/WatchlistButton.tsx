"use client"

import { useWatchlistStatus } from "@/hooks/useWatchlistStatus"
import { Check, Plus } from "lucide-react"
import { apiClient } from "@/lib/api"

interface WatchlistButtonProps {
  mediaId: string
  mediaType?: "movie" | "serie" | "episode"
}

/** Botón "Guardar en watchlist" estilo legacy (watchlist-btn) dentro de la barra del reproductor.
 *
 * Usa un dominio de watchlist separado (GET/POST/DELETE /watchlist/me/{type}/{id}),
 * independiente de favoritos ("Me gusta"). El estado se sincroniza con el
 * servidor al montar.
 */
export function WatchlistButton({
  mediaId,
  mediaType = "movie",
}: WatchlistButtonProps) {
  const { inWatchlist, busy, toggleWatchlist, isLoaded } = useWatchlistStatus(
    mediaId,
    mediaType,
  )

  return (
    <button
      className={`play-ctrl-btn watchlist-btn${inWatchlist ? ' saved' : ''}${busy ? ' loading' : ''}`}
      onClick={toggleWatchlist}
      disabled={busy || !isLoaded}
    >
      {inWatchlist ? <Check aria-hidden="true" /> : <Plus aria-hidden="true" />}
      <span className="watchlist-text">
        {inWatchlist ? 'Guardado' : 'Guardar'}
      </span>
    </button>
  )
}
