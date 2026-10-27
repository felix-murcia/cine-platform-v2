"use client"

import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'

interface Comment {
  id: string
  user_id: string
  username: string
  movie_id: string
  movie_title?: string
  text: string
  created_at?: string | null
}

interface CommentPage {
  items: Comment[]
  total: number
  limit: number
  offset: number
}

export function useComments(movieId: string) {
  return useQuery({
    queryKey: ['comments', movieId],
    queryFn: async () => {
      return apiClient.get<CommentPage>(`/comments/movie/${movieId}?limit=20&offset=0`)
    },
    enabled: !!movieId,
  })
}

interface CommentListProps {
  movieId: string
}

export function CommentList({ movieId }: CommentListProps) {
  const { data, isLoading, error } = useComments(movieId)

  if (isLoading) {
    return (
      <div className="bg-cine-secondary/5 border border-cine-secondary/20 rounded-lg p-6">
        <h3 className="font-semibold text-cine-secondary mb-4">Comentarios</h3>
        <p className="text-cine-secondary/70">Cargando comentarios...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-cine-secondary/5 border border-cine-secondary/20 rounded-lg p-6">
        <h3 className="font-semibold text-cine-secondary mb-4">Comentarios</h3>
        <p className="text-red-500">Error cargando comentarios</p>
      </div>
    )
  }

  const items = data?.items ?? []

  if (items.length === 0) {
    return (
      <div className="bg-cine-secondary/5 border border-cine-secondary/20 rounded-lg p-6">
        <h3 className="font-semibold text-cine-secondary mb-4">Comentarios</h3>
        <p className="text-cine-secondary/70">No hay comentarios aún</p>
      </div>
    )
  }

  return (
    <div className="bg-cine-secondary/5 border border-cine-secondary/20 rounded-lg p-6">
      <h3 className="font-semibold text-cine-secondary mb-4">
        Comentarios ({items.length})
      </h3>
      <div className="space-y-4">
        {items.map((comment) => (
          <div key={comment.id} className="flex flex-col gap-2">
            <span className="font-medium text-cine-secondary">{comment.username}</span>
            <p className="text-cine-secondary/70">{comment.text}</p>
            {comment.created_at && (
              <span className="text-xs text-cine-secondary/50">
                {new Date(comment.created_at).toLocaleDateString('es-ES')}
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
