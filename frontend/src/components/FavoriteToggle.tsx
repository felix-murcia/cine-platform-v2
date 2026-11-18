"use client"

import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { apiClient } from '@/lib/api'
import styles from './FavoriteToggle.module.css'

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
 * sesión en el backend). No usa optimistic update: tras una mutación exitosa
 * invalida las queries de favoritos para que se refetcheen; si falla
 * (403 CSRF, 401 sesión caducada), no cambia el estado del botón y muestra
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
      queryClient.invalidateQueries({ queryKey: ['favorites', userId] })
      queryClient.invalidateQueries({ queryKey: ['favorite', mediaType, mediaId] })
    },
    onError: (err: Error) => {
      setError(err.message)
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
      className={`${styles.button} ${className ?? ''}`}
    >
      <span className={styles.icon} aria-hidden="true">
        {isMutating
          ? <span className={styles.loading}>…</span>
          : isFavorited
          ? <span className={styles.filled}>★</span>
          : '☆'}
      </span>
    </button>
  )
}