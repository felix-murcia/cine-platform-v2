"use client"

import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'

interface Comment {
  id: string
  user_id: string
  username: string
  movie_id: string
  movie_title?: string
  comment_text: string
  created_at?: string | null
}

interface CommentPage {
  items: Comment[]
  total: number
  limit: number
  offset: number
}

interface CurrentUser {
  id: string
  role: string
}

interface CommentListProps {
  movieId: string
  currentUser?: CurrentUser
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

function _esAutorOAdmin(comment: Comment, currentUser: CurrentUser): boolean {
  if (currentUser.role === 'ROLE_ADMIN') return true
  return comment.user_id === currentUser.id
}

export function CommentList({ movieId, currentUser }: CommentListProps) {
  const { data, isLoading, error } = useComments(movieId)

  if (isLoading) {
    return (
      <div className="bg-cine-secondary-5 border border-cine-secondary-20 rounded-lg p-6">
        <h3 className="font-semibold text-cine-secondary mb-4">Comentarios</h3>
        <p className="text-cine-secondary-70">Cargando comentarios...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-cine-secondary-5 border border-cine-secondary-20 rounded-lg p-6">
        <h3 className="font-semibold text-cine-secondary mb-4">Comentarios</h3>
        <p className="text-red-500">Error cargando comentarios</p>
      </div>
    )
  }

  const items = data?.items ?? []

  if (items.length === 0) {
    return (
      <div className="bg-cine-secondary-5 border border-cine-secondary-20 rounded-lg p-6">
        <h3 className="font-semibold text-cine-secondary mb-4">Comentarios</h3>
        {currentUser ? (
          <>
            <p className="text-cine-secondary-70">No hay comentarios todavía</p>
            <p className="text-cine-secondary-70 text-sm">Sé el primero en comentar.</p>
          </>
        ) : (
          <>
            <p className="text-cine-secondary-70">No hay comentarios todavía</p>
            <p className="text-cine-secondary-70 text-sm">Inicia sesión para comentar.</p>
            <Link href="/login" className="text-cine-accent hover:underline">
              Iniciar sesión
            </Link>
          </>
        )}
      </div>
    )
  }

  return (
    <div className="bg-cine-secondary-5 border border-cine-secondary-20 rounded-lg p-6">
      <h3 className="font-semibold text-cine-secondary mb-4">
        Comentarios ({items.length})
      </h3>
      <div className="space-y-4">
        {items.map((comment) => {
          const esAutorOAdmin =
            currentUser && _esAutorOAdmin(comment, currentUser)
          return (
            <div key={comment.id} className="flex flex-col gap-2">
              <div className="flex items-center gap-2">
                <span className="font-medium text-cine-secondary">
                  {comment.username}
                </span>
                {esAutorOAdmin && (
                  <>
                    <button
                      disabled
                      className="text-xs text-cine-accent hover:underline px-2 py-1"
                    >
                      Editar
                    </button>
                    <button
                      disabled
                      className="text-xs text-red-500 hover:underline px-2 py-1"
                    >
                      Borrar
                    </button>
                  </>
                )}
              </div>
              <p className="text-cine-secondary-70">{comment.comment_text}</p>
              {comment.created_at && (
                <span className="text-xs text-cine-secondary-50">
                  {new Date(comment.created_at).toLocaleDateString('es-ES')}
                </span>
              )}
            </div>
          )
        })}
      </div>
      {!currentUser && (
        <p className="mt-4 text-cine-secondary-70 text-sm">
          Inicia sesión para comentar.{' '}
          <Link href="/login" className="text-cine-accent hover:underline">
            Iniciar sesión
          </Link>
        </p>
      )}
    </div>
  )
}
