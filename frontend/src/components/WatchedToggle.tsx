"use client"

import { useEffect } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Eye, EyeOff } from 'lucide-react'
import { apiClient } from '@/lib/api'

export interface SavedProgress {
  is_completed: boolean
}

interface WatchedToggleProps {
  movieId: string
  /** Último progreso que el reproductor guardó como visto. */
  saved?: SavedProgress
}

/** Interruptor «Vista» de la barra del reproductor. */
export function WatchedToggle({ movieId, saved }: WatchedToggleProps) {
  const queryClient = useQueryClient()
  const path = `/player/progress/me/movie/${encodeURIComponent(movieId)}`
  // Sin progreso la API responde 404: la película no está vista.
  const progress = useQuery({
    queryKey: ['progress', 'movie', movieId],
    queryFn: () => apiClient.get<SavedProgress>(path),
    retry: false,
    gcTime: 0,
  })
  const watched = !progress.isError && Boolean(progress.data?.is_completed)

  useEffect(() => {
    if (saved) queryClient.setQueryData(['progress', 'movie', movieId], saved)
  }, [saved, movieId, queryClient])

  const change = useMutation({
    mutationFn: () =>
      watched
        ? apiClient.delete(path)
        : apiClient.post('/player/progress', {
            media_type: 'movie',
            media_id: movieId,
            is_completed: true,
          }),
    // El catálogo muestra la marca: hay que volver a pedirlo.
    onSuccess: () => queryClient.invalidateQueries(),
  })
  const Icon = watched ? Eye : EyeOff

  return (
    <>
      <button
        type="button"
        className={`play-ctrl-btn watched-btn${watched ? ' on' : ''}`}
        aria-pressed={watched}
        onClick={() => change.mutate()}
        disabled={change.isPending || progress.isLoading}
      >
        <Icon aria-hidden="true" />
        <span className="watched-text">Vista</span>
      </button>
      {change.isError && <p role="alert">No se pudo cambiar la marca.</p>}
    </>
  )
}
