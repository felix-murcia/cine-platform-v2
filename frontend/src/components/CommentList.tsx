"use client"

import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { apiClient } from '@/lib/api'
import { queryClient } from '@/lib/queryClient'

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
  // El backend envia el rol en minuscula ("admin" | "user"); coincide con
  // AdminGuard (role === 'admin').
  if (currentUser.role === 'admin') return true
  return comment.user_id === currentUser.id
}

function CommentItem({
  comment,
  isAuthorOrAdmin,
  movieId,
  editingId,
  setEditingId,
}: {
  comment: Comment
  isAuthorOrAdmin: boolean
  movieId: string
  editingId: string | null
  setEditingId: (id: string | null) => void
}) {
  const [text, setText] = useState(comment.comment_text)
  const [saving, setSaving] = useState(false)
  const [editError, setEditError] = useState<string | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  const isEditing = editingId === comment.id

  // Al entrar en modo edicion, arranca el textarea con el texto actual del
  // servidor (no con lo que quedara de una edicion previa cancelada). Se hace
  // en efecto (no en el cuerpo del render) para no sobrescribir lo que el
  // usuario escribe mientras edita.
  useEffect(() => {
    if (isEditing) {
      setText(comment.comment_text)
      setEditError(null)
    }
  }, [isEditing, comment.comment_text])

  const handleSave = async () => {
    if (!text.trim()) {
      setEditError('El texto no puede estar vacio.')
      return
    }
    setEditError(null)
    setSaving(true)
    try {
      await apiClient.put(`/comments/${comment.id}`, {
        movie_id: comment.movie_id,
        comment_text: text,
      })
      queryClient.invalidateQueries({ queryKey: ['comments', movieId] })
      setEditingId(null)
    } catch {
      setEditError('No se pudo guardar el comentario. Inténtalo de nuevo.')
    } finally {
      setSaving(false)
    }
  }

  const handleCancel = () => {
    setText(comment.comment_text)
    setEditError(null)
    setEditingId(null)
  }

  const handleDelete = async () => {
    if (
      !window.confirm(
        '¿Borrar este comentario? Esta accion no se puede deshacer.',
      )
    ) {
      return
    }
    setDeleteError(null)
    setDeleting(true)
    try {
      await apiClient.delete(`/comments/${comment.id}`)
      queryClient.invalidateQueries({ queryKey: ['comments', movieId] })
    } catch {
      setDeleteError('No se pudo borrar el comentario. Inténtalo de nuevo.')
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div key={comment.id} className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <span className="font-medium text-cine-secondary">{comment.username}</span>
        {isAuthorOrAdmin && !isEditing && (
          <>
            <button
              onClick={() => setEditingId(comment.id)}
              className="text-xs text-cine-accent hover:underline px-2 py-1"
            >
              Editar
            </button>
            <button
              onClick={handleDelete}
              disabled={deleting}
              className="text-xs text-red-500 hover:underline px-2 py-1 disabled:opacity-50"
            >
              Borrar
            </button>
          </>
        )}
      </div>

      {isEditing ? (
        <div className="flex flex-col gap-2">
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Editar comentario..."
            rows={3}
            disabled={saving}
            className="w-full bg-cine-secondary border border-cine-secondary-20 text-cine-secondary rounded px-3 py-2 focus:outline-none focus:border-cine-accent"
          />
          {editError && (
            <p className="text-red-500 text-sm" role="alert">
              {editError}
            </p>
          )}
          <div className="flex items-end gap-2">
            <button
              onClick={handleCancel}
              disabled={saving}
              className="text-xs text-cine-secondary hover:underline px-2 py-1 disabled:opacity-50"
            >
              Cancelar
            </button>
            <button
              onClick={handleSave}
              disabled={!text.trim() || saving}
              className="text-xs bg-cine-accent text-white px-3 py-1 rounded hover:opacity-90 disabled:opacity-50 transition"
            >
              {saving ? 'Guardando...' : 'Guardar'}
            </button>
          </div>
        </div>
      ) : (
        <p className="text-cine-secondary-70">{comment.comment_text}</p>
      )}

      {deleteError && (
        <p className="text-red-500 text-sm" role="alert">
          {deleteError}
        </p>
      )}

      {comment.created_at && !isEditing && (
        <span className="text-xs text-cine-secondary-50">
          {new Date(comment.created_at).toLocaleDateString('es-ES')}
        </span>
      )}
    </div>
  )
}

export function CommentList({ movieId, currentUser }: CommentListProps) {
  const { data, isLoading, error } = useComments(movieId)
  const [editingId, setEditingId] = useState<string | null>(null)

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
          const esAutorOAdmin = currentUser
            ? _esAutorOAdmin(comment, currentUser)
            : false
          return (
            <CommentItem
              key={comment.id}
              comment={comment}
              isAuthorOrAdmin={esAutorOAdmin}
              movieId={movieId}
              editingId={editingId}
              setEditingId={setEditingId}
            />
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
