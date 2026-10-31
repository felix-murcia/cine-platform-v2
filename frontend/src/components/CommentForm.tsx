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
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { user } = useAuthStore.getState()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!text.trim() || !user) return
    setError(null)
    setSubmitting(true)
    try {
      // user_id y username se toman de la sesion: el backend los rechaza con 400
      // si el cliente los envia en el body.
      await apiClient.post('/comments', {
        movie_id: movieId,
        comment_text: text,
        movie_title: '',
      })
      setText('')
      queryClient.invalidateQueries({ queryKey: ['comments', movieId] })
    } catch {
      setError('No se pudo publicar el comentario. Inténtalo de nuevo.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="bg-cine-secondary-5 border border-cine-secondary-20 rounded-lg p-6 mt-8">
      <h3 className="font-semibold text-cine-secondary mb-4">Agregar comentario</h3>
      <div className="flex flex-col gap-3">
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Escribe tu comentario..."
          rows={3}
          disabled={submitting}
          className="w-full bg-cine-secondary border border-cine-secondary-20 text-cine-secondary rounded px-3 py-2 focus:outline-none focus:border-cine-accent"
        />
        {error && (
          <p className="text-red-500 text-sm" role="alert">
            {error}
          </p>
        )}
        <button
          type="submit"
          disabled={!text.trim() || !user || submitting}
          className="bg-cine-accent text-white px-4 py-2 rounded-md font-medium disabled:opacity-50 hover:opacity-90 transition"
        >
          {submitting ? 'Publicando...' : 'Publicar'}
        </button>
      </div>
    </form>
  )
}
