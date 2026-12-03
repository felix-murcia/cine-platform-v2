"use client"

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { EyeOff } from 'lucide-react'
import { apiClient } from '@/lib/api'

export function MarkUnwatchedButton({ movieId }: { movieId: string }) {
  const queryClient = useQueryClient()
  const path = `/player/progress/me/movie/${encodeURIComponent(movieId)}`
  // Sin progreso la API responde 404: no hay nada que desmarcar.
  const progress = useQuery({
    queryKey: ['progress', 'movie', movieId],
    queryFn: () => apiClient.get<{ is_completed: boolean }>(path),
    retry: false,
    gcTime: 0,
  })
  const unwatch = useMutation({
    mutationFn: () => apiClient.delete(path),
    // El catálogo muestra la marca: hay que volver a pedirlo.
    onSuccess: () => queryClient.invalidateQueries(),
  })

  if (!progress.data?.is_completed || unwatch.isSuccess) return null

  return (
    <div className="unwatch">
      <button
        type="button"
        className="unwatch-btn"
        onClick={() => unwatch.mutate()}
        disabled={unwatch.isPending}
      >
        <EyeOff size={16} aria-hidden="true" />
        Marcar como no vista
      </button>
      {unwatch.isError && <p role="alert">No se pudo quitar la marca.</p>}
    </div>
  )
}
