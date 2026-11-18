"use client"

import { useState } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { queryClient } from '@/lib/queryClient'

interface CommentFormProps {
  movieId: string
}

export function CommentForm({ movieId }: CommentFormProps) {
  const [text, setText] = useState('')
  const [isSpoiler, setIsSpoiler] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { user } = useAuthStore.getState()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!text.trim() || !user) return
    setError(null)
    setSubmitting(true)
    try {
      await apiClient.post('/comments', {
        movie_id: movieId,
        movie_title: '',
        comment_text: text,
        is_spoiler: isSpoiler,
      })
      setText('')
      setIsSpoiler(false)
      queryClient.invalidateQueries({ queryKey: ['comments', movieId] })
    } catch {
      setError('No se pudo publicar el comentario. Inténtalo de nuevo.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="comment-form-container">
      <h3 className="font-semibold text-cine-secondary mb-4">Agregar comentario</h3>
      <div className="flex flex-col gap-3">
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Escribe un comentario…"
          rows={3}
          disabled={submitting}
        />
        {error && (
          <p className="text-red-500 text-sm" role="alert">
            {error}
          </p>
        )}
        <div className="comment-options">
          <label>
            <input
              type="checkbox"
              checked={isSpoiler}
              onChange={(e) => setIsSpoiler(e.target.checked)}
            />
            Contiene spoiler
          </label>
          <button
            type="submit"
            disabled={!text.trim() || !user || submitting}
            className="btn-primary"
          >
            {submitting ? 'Publicando…' : 'Publicar'}
          </button>
        </div>
      </div>
    </form>
  )
}
