"use client"

import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { apiClient } from '@/lib/api'

interface FavoriteToggleProps {
  userId: string
  mediaType: string
  mediaId: string
  isFavorited: boolean
  className?: string
}

/**
 * Botón toggle de favorito.
 *
 * Las peticiones van a /watchlist/favorites/me (el user_id se toma de la
 * sesion en el backend). No usa optimistic update: tras una mutacion exitosa
 * invalida las queries de favoritos para que se refetcheen; si falla
 * (403 CSRF, 401 sesion caducada), no cambia el estado del botón y muestra
 * el error.
 */
export function FavoriteToggle({
  userId,
  mediaType,
  mediaId,
  isFavorited,
  className,
}: FavoriteToggleProps) {
  const queryClient = useQueryClient()
  const [error, setError] = useState<string | null>(null)

  const mutate = useMutation({
    mutationFn: async () => {
      if (isFavorited) {
        await apiClient.delete(
          `/watchlist/favorites/me/${mediaType}/${mediaId}`
        )
      } else {
        await apiClient.post('/watchlist/favorites', {
          media_type: mediaType,
          media_id: mediaId,
        })
      }
    },
    onSuccess: () => {
      setError(null)
      // Refetch simple: invalido queries de favoritos para que se refresquen
      // tras la mutacion. 'favorite' + mediaType + mediaId coincide con
      // useIsFavorite; 'favorites' + userId coincide con useFavorites.
      queryClient.invalidateQueries({ queryKey: ['favorites', userId] })
      queryClient.invalidateQueries({ queryKey: ['favorite', mediaType, mediaId] })
    },
    onError: (err: Error) => {
      setError(err.message)
      // No cambiamos isFavorited: el padre lo controla y no se re-renderiza
      // con un estado inconsistente si la mutacion falló.
    },
  })

  const toggleFavorite = (e: React.MouseEvent) => {
    e.stopPropagation()
    setError(null)
    mutate.mutate()
  }

  const isMutating = mutate.isPending

  const accessibleLabel = error
    ? (isFavorited ? 'Error al quitar' : 'Error al agregar')
    : (isFavorited ? 'Quitar de favoritos' : 'Agregar a favoritos')

  return (
    <button
      type="button"
      aria-label={accessibleLabel}
      title={error ?? accessibleLabel}
      onClick={toggleFavorite}
      disabled={isMutating}
      className={`absolute top-3 right-3 z-10 flex items-center gap-1 px-2 py-1 rounded-full border border-white/20 bg-white/5 text-white text-xs transition opacity-0 group-hover:opacity-100 ${className ?? ''}`}>
      {isMutating ? '…' : isFavorited ? '★' : '☆'}
    </button>
  )
}