"use client"

import { useState } from 'react'
import { HeartIcon } from '@/lib/icons'
import { apiClient } from '@/lib/api'

interface LikeButtonProps {
  mediaId: string
}

/**
 * Botón "Me gusta" (estilo legacy).
 * MApear a favoritos de V2: POST /watchlist/favorites (add) / DELETE (remove).
 */
export function LikeButton({ mediaId }: LikeButtonProps) {
  const [liked, setLiked] = useState(false)
  const [busy, setBusy] = useState(false)

  const toggleLike = async () => {
    setBusy(true)
    try {
      if (liked) {
        await apiClient.delete(`/watchlist/favorites/me/${encodeURIComponent(mediaId)}`)
      } else {
        await apiClient.post('/watchlist/favorites', {
          media_type: 'movie',
          media_id: mediaId,
        })
      }
      setLiked(!liked)
    } catch {
      // ignore: se resincroniza por query
    } finally {
      setBusy(false)
    }
  }

  return (
    <button
      className={`play-like-btn${liked ? ' liked' : ''}${busy ? ' loading' : ''}`}
      onClick={toggleLike}
      disabled={busy}
    >
      <span className="play-like-icon">
        <HeartIcon filled={liked} />
      </span>
      <span>{liked ? 'Te gusta' : 'Me gusta'}</span>
    </button>
  )
}