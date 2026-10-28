"use client"

import { apiClient } from '@/lib/api'

interface FavoriteToggleProps {
  userId: string
  mediaType: string
  mediaId: string
  isFavorited: boolean
  className?: string
}

export function FavoriteToggle({ userId, mediaType, mediaId, isFavorited, className }: FavoriteToggleProps) {
  const toggleFavorite = async (e: React.MouseEvent) => {
    e.stopPropagation()
    if (isFavorited) {
      await apiClient.delete(`/watchlist/favorites/${userId}/${mediaType}/${mediaId}`)
    } else {
      await apiClient.post('/watchlist/favorites', {
        user_id: userId,
        media_type: mediaType,
        media_id: mediaId,
      })
    }
  }

  return (
    <button
      onClick={toggleFavorite}
      className={`flex items-center gap-2 px-4 py-2 rounded border font-medium transition text-sm ${className ?? ''} ${isFavorited
        ? 'bg-cine-accent text-white border-cine-accent'
        : 'bg-cine-secondary-5 text-cine-secondary border-cine-secondary-30 hover:bg-cine-secondary-10'
      }`}
    >
      {isFavorited ? 'Quitar de favoritos' : 'Agregar a favoritos'}
    </button>
  )
}
