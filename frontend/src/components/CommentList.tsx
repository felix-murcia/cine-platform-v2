"use client"

import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { apiClient } from '@/lib/api'
import { queryClient } from '@/lib/queryClient'
import type { Comment, CommentPage } from '@/types/domain'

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
  if (currentUser.role === 'admin') return true
  return comment.user_id === currentUser.id
}

function formatTime(iso?: string | null): string {
  if (!iso) return ''
  return new Date(iso).toLocaleString('es-ES', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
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
  const [spoilerRevealed, setSpoilerRevealed] = useState(false)

  const isEditing = editingId === comment.id
  const isSpoiler = Boolean(comment.is_spoiler) && !spoilerRevealed
  const isHidden = Boolean(comment.is_hidden)

  useEffect(() => {
    if (isEditing) {
      setText(comment.comment_text)
      setEditError(null)
    }
  }, [isEditing, comment.comment_text])

  const handleSave = async () => {
    if (!text.trim()) {
      setEditError('El texto no puede estar vacío.')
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
        '¿Borrar este comentario? Esta acción no se puede deshacer.',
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

  const avatarUrl = comment.avatar_url || '/images/default-avatar.svg'

  return (
    <div
      key={comment.id}
      className={`comment${isSpoiler ? ' spoiler' : ''}${isHidden ? ' hidden' : ''}`}
    >
      <div className="comment-header">
        <img
          className="comment-avatar"
          src={avatarUrl}
          alt={comment.username || 'usuario'}
          loading="lazy"
        />
        <span className="comment-author">{comment.username || 'Usuario'}</span>
        {comment.created_at && (
          <span className="comment-time">{formatTime(comment.created_at)}</span>
        )}
        {comment.is_edited && (
          <span className="comment-edited">(editado)</span>
        )}
        {isSpoiler && <span className="spoiler-badge">⚠ SPOILER</span>}
        {isHidden && <span className="hidden-badge">🚫 Oculto</span>}
      </div>

      {isSpoiler && !spoilerRevealed && (
        <span className="spoiler-warning" onClick={() => setSpoilerRevealed(true)} role="button">
          Ver contenido (spoiler)
        </span>
      )}

      {isEditing ? (
        <div className="edit-form-container">
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Editar comentario..."
            rows={3}
            disabled={saving}
            className="edit-form"
          />
          {editError && (
            <p className="text-red-500 text-sm" role="alert">
              {editError}
            </p>
          )}
          <div className="edit-options">
            <button
              type="button"
              className="btn-cancel"
              onClick={handleCancel}
              disabled={saving}
            >
              Cancelar
            </button>
            <button
              onClick={handleSave}
              disabled={!text.trim() || saving}
              className="btn-submit-edit"
            >
              {saving ? 'Guardando...' : 'Guardar'}
            </button>
          </div>
        </div>
      ) : (
        <div className="comment-content">
          {isSpoiler && !spoilerRevealed ? (
            <span className="spoiler-warning" onClick={() => setSpoilerRevealed(true)} role="button">
              Contenido oculto (spoiler) — hacer clic para revelar
            </span>
          ) : (
            comment.comment_text
          )}
        </div>
      )}

      {deleteError && (
        <p className="text-red-500 text-sm" role="alert">{deleteError}</p>
      )}

      <div className="comment-actions">
        {!isEditing && <button className="reply-btn">Responder</button>}
        {isAuthorOrAdmin && !isEditing && (
          <>
            <button
              onClick={() => setEditingId(comment.id)}
              className="edit-btn"
            >
              Editar
            </button>
            <button
              onClick={handleDelete}
              disabled={deleting}
              className="delete-btn disabled:opacity-50"
            >
              Borrar
            </button>
          </>
        )}
        <span className="like-count">{comment.likes_count || 0} me gusta</span>
      </div>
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
        <p className="text-cine-secondary-70">Cargando comentarios…</p>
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
      <div className="no-comments">
        {currentUser ? (
          <>
            <p className="text-cine-secondary-70">No hay comentarios todavía</p>
            <p className="text-cine-secondary-70 text-sm">
              Sé el primero en comentar.
            </p>
          </>
        ) : (
          <>
            <p className="text-cine-secondary-70">No hay comentarios todavía</p>
            <p className="text-cine-secondary-70 text-sm">
              Inicia sesión para comentar.
            </p>
            <Link href="/login" className="text-cine-accent hover:underline">
              Iniciar sesión
            </Link>
          </>
        )}
      </div>
    )
  }

  return (
    <>
      <div className="comments-list">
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
    </>
  )
}
