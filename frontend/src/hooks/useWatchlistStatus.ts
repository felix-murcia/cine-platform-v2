"use client"

import { useState, useEffect, useCallback } from "react"
import { apiClient } from "@/lib/api"

type MediaType = "movie" | "serie" | "episode"

/**
 * Hook que sincroniza el estado de watchlist de un contenido con el servidor.
 * Consulta GET /watchlist/me/{media_type}/{media_id} al montar para conocer
 * el estado real, y expone toggleWatchlist() para alternar.
 */
export function useWatchlistStatus(
  mediaId: string | undefined,
  mediaType: MediaType = "movie",
) {
  const [inWatchlist, setInWatchlist] = useState<boolean | null>(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    if (!mediaId) {
      setInWatchlist(null)
      return
    }
    try {
      const data = await apiClient.get<{ in_watchlist: boolean }>(
        `/watchlist/me/${mediaType}/${encodeURIComponent(mediaId)}`,
      )
      setInWatchlist(!!data.in_watchlist)
    } catch {
      setInWatchlist(null)
    }
  }, [mediaId, mediaType])

  useEffect(() => {
    load()
  }, [load])

  const toggleWatchlist = useCallback(async (): Promise<boolean> => {
    if (!mediaId || inWatchlist === null) return inWatchlist ?? false

    setBusy(true)
    try {
      if (inWatchlist) {
        await apiClient.delete(
          `/watchlist/me/${mediaType}/${encodeURIComponent(mediaId)}`,
        )
        setInWatchlist(false)
        return false
      } else {
        await apiClient.post("/watchlist", {
          media_type: mediaType,
          media_id: mediaId,
        })
        setInWatchlist(true)
        return true
      }
    } finally {
      setBusy(false)
    }
  }, [mediaId, mediaType, inWatchlist])

  return {
    inWatchlist: inWatchlist ?? false,
    busy,
    toggleWatchlist,
    isLoaded: inWatchlist !== null,
  }
}
