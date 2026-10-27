"use client"

import { useState } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'

interface CommentFormProps {
  movieId: string
}

export function CommentForm({ movieId }: CommentFormProps) {
  const [text, setText] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const { user } = useAuthStore.getState()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!text.trim() || !user) return
    setSubmitting(true)
    try {
      await apiClient.post('/comments', {
        user_id: user.id,
        username: user.username,
        movie_id: movieId,
        movie_title: '',
        text,
      })
      setText('')
    } catch (error) {
      console.error('Error agregando comentario:', error)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="bg-cine-secondary/5 border border-cine-secondary/20 rounded-lg p-6 mt-8">
      <h3 className="font-semibold text-cine-secondary mb-4">Agregar comentario</h3>
      <div className="flex flex-col gap-3">
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Escribe tu comentario..."
          rows={3}
          className="w-full bg-cine-secondary border border-cine-secondary/20 text-cine-secondary rounded px-3 py-2 focus:outline-none focus:border-cine-accent"
          disabled={submitting}
        />
        <button
          type="submit"
          disabled={!text.trim() || !user || submitting}
          className="bg-cine-accent text-white px-4 py-2 rounded-md font-medium disabled:opacity-50 hover:opacity-90 transition"
        >
          {submitting ? 'Enviando...' : 'Comentar'}
        </button>
      </div>
    </form>
  )
}
