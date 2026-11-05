"use client"

import { useState } from 'react'
import { GripVerticalIcon } from '@/lib/icons'
import { apiClient } from '@/lib/api'

interface WatchlistButtonProps {
  mediaId: string
}

/** Botón "Guardar en watchlist" estilo legacy (watchlist-btn) dentro de la barra del reproductor. */
export function WatchlistButton({ mediaId }: WatchlistButtonProps) {
  const [added, setAdded] = useState(false)
  const [busy, setBusy] = useState(false)

  const toggle = async () => {
    setBusy(true)
    try {
      if (added) {
        await apiClient.delete(`/watchlist/favorites/me/${encodeURIComponent(mediaId)}`)
      } else {
        await apiClient.post('/watchlist/favorites', {
          media_type: 'movie',
          media_id: mediaId,
        })
      }
      setAdded(!added)
    } catch {
      // ignore
    } finally {
      setBusy(false)
    }
  }

  return (
    <button
      className={`play-ctrl-btn watchlist-btn${added ? ' saved' : ''}${busy ? ' loading' : ''}`}
      onClick={toggle}
      disabled={busy}
    >
      <GripVerticalIcon width={15} height={15} />
      <span className="watchlist-text">{added ? 'Guardado' : 'Guardar'}</span>
    </button>
  )
}
