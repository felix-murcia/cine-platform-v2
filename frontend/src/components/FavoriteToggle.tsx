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

  if (error) {
    return (
      <button
        onClick={toggleFavorite}
        disabled={isMutating}
        className={`flex items-center gap-2 px-4 py-2 rounded border font-medium transition text-sm ${className ?? ''} bg-red-900/30 text-red-400 border-red-500`}
        title={error}
      >
        {isFavorited ? 'Error al quitar' : 'Error al agregar'}
      </button>
    )
  }

  return (
    <button
      onClick={toggleFavorite}
      disabled={isMutating}
      className={`flex items-center gap-2 px-4 py-2 rounded border font-medium transition text-sm ${className ?? ''} ${isFavorited
        ? 'bg-cine-accent text-white border-cine-accent'
        : 'bg-cine-secondary-5 text-cine-secondary border-cine-secondary-30 hover:bg-cine-secondary-10'
      }`}
    >
      {isMutating ? '…' : isFavorited ? 'Quitar de favoritos' : 'Agregar a favoritos'}
    </button>
  )
}
