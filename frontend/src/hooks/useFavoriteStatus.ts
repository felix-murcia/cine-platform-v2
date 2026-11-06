"use client"

import { useState, useEffect, useCallback } from "react"
import { apiClient } from "@/lib/api"

type MediaType = "movie" | "serie" | "episode"

/**
 * Hook que sincroniza el estado de favorito de un contenido con el servidor.
 * Consulta GET /watchlist/favorites/me/{media_type}/{media_id} al montar para
 * conocer el estado real, y expone toggleFavorite() para alternar.
 */
export function useFavoriteStatus(
  mediaId: string | undefined,
  mediaType: MediaType = "movie",
) {
  const [isFavorite, setIsFavorite] = useState<boolean | null>(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    if (!mediaId) {
      setIsFavorite(null)
      return
    }
    try {
      const data = await apiClient.get<{ favorite: boolean }>(
        `/watchlist/favorites/me/${mediaType}/${encodeURIComponent(mediaId)}`,
      )
      setIsFavorite(!!data.favorite)
    } catch {
      // Si falla (401, sin sesión, etc.), dejamos null para no asumir estado.
      setIsFavorite(null)
    }
  }, [mediaId, mediaType])

  useEffect(() => {
    load()
  }, [load])

  const toggleFavorite = useCallback(async (): Promise<boolean> => {
    if (!mediaId || isFavorite === null) return isFavorite ?? false

    setBusy(true)
    try {
      if (isFavorite) {
        await apiClient.delete(
          `/watchlist/favorites/me/${mediaType}/${encodeURIComponent(mediaId)}`,
        )
        setIsFavorite(false)
        return false
      } else {
        await apiClient.post("/watchlist/favorites", {
          media_type: mediaType,
          media_id: mediaId,
        })
        setIsFavorite(true)
        return true
      }
    } finally {
      setBusy(false)
    }
  }, [mediaId, mediaType, isFavorite])

  return { isFavorite: isFavorite ?? false, busy, toggleFavorite, isLoaded: isFavorite !== null }
}
