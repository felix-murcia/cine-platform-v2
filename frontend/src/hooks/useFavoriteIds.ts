"use client"

import { useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'

import { LIST_STALE_MS } from '@/lib/listStaleTime'
import { apiClient } from '@/lib/api'
import { useAuthStore } from '@/stores/authStore'

export interface FavoriteItem {
  id: string
  user_id: string
  media_type: string
  media_id: string
  created_at?: string | null
}

const EMPTY_FAVORITES: ReadonlySet<string> = new Set()

/**
 * Favoritos del usuario en una sola petición.
 *
 * El catálogo pintaba una tarjeta por película y cada tarjeta pedía su propio
 * estado de favorito (N+1). Este hook resuelve la lista completa una vez y
 * expone un Set de media_id para que las tarjetas solo consulten en memoria.
 */
export function useFavoriteIds(mediaType: 'movie' | 'serie') {
  const { user, isLoading } = useAuthStore()

  const query = useQuery({
    staleTime: LIST_STALE_MS,
    queryKey: ['favorites', user?.id],
    queryFn: async () => {
      return apiClient.get<FavoriteItem[]>('/watchlist/favorites/me')
    },
    enabled: !!user && !isLoading,
  })

  const favoriteIds = useMemo(() => {
    if (!query.data) return EMPTY_FAVORITES

    return new Set(
      query.data
        .filter((item) => item.media_type === mediaType)
        .map((item) => item.media_id),
    )
  }, [query.data, mediaType])

  return {
    favoriteIds,
    isLoading: query.isLoading,
    isError: query.isError,
  }
}
