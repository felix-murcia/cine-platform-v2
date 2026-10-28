"use client"

import { useState } from 'react'
import { apiClient } from '@/lib/api'

interface MovieCreateFormProps {
  onSuccess?: (movie: any) => void
}

export function MovieCreateForm({ onSuccess }: MovieCreateFormProps = {}) {
  const [form, setForm] = useState({
    title: '',
    year: '',
    genre: '',
    plot: '',
    poster: '',
  })
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [created, setCreated] = useState<boolean>(false)

  const handleChange = (key: string, value: string) => {
    setForm((prev) => ({ ...prev, [key]: value }))
    setError(null)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.title.trim()) {
      setError('El título es obligatorio')
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      const payload = {
        title: form.title.trim(),
        year: form.year ? parseInt(form.year, 10) : undefined,
        genre: form.genre || undefined,
        plot: form.plot || undefined,
        poster: form.poster || undefined,
      }
      const data = await apiClient.post('/catalog/movies', payload)
      setCreated(true)
      onSuccess?.(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error creando la película')
    } finally {
      setSubmitting(false)
    }
  }

  if (created) {
    return (
      <div className="bg-cine-secondary-5 border border-cine-secondary-20 rounded-lg p-6 text-center">
        <p className="text-green-400 font-medium">Película creada correctamente</p>
      </div>
    )
  }

  return (
    <form onSubmit={handleSubmit} className="bg-cine-secondary-5 border border-cine-secondary-20 rounded-lg p-6 max-w-lg mx-auto">
      <h3 className="font-semibold text-cine-secondary mb-6">Crear Película</h3>

      {error && (
        <div className="mb-4 p-3 rounded bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
          {error}
        </div>
      )}

      <div className="space-y-4">
        <div>
          <label htmlFor="create-title" className="block text-sm text-cine-secondary-70 mb-1">
            Título *
          </label>
          <input
            id="create-title"
            type="text"
            value={form.title}
            onChange={(e) => handleChange('title', e.target.value)}
            placeholder="Ej. Matrix"
            className="w-full bg-cine-secondary border border-cine-secondary-20 text-cine-secondary rounded px-3 py-2 focus:outline-none focus:border-cine-accent"
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label htmlFor="create-year" className="block text-sm text-cine-secondary-70 mb-1">
              Año
            </label>
            <input
              id="create-year"
              type="number"
              value={form.year}
              onChange={(e) => handleChange('year', e.target.value)}
              placeholder="Ej. 2024"
              className="w-full bg-cine-secondary border border-cine-secondary-20 text-cine-secondary rounded px-3 py-2 focus:outline-none focus:border-cine-accent"
            />
          </div>
          <div>
            <label htmlFor="create-genre" className="block text-sm text-cine-secondary-70 mb-1">
              Género
            </label>
            <input
              id="create-genre"
              type="text"
              value={form.genre}
              onChange={(e) => handleChange('genre', e.target.value)}
              placeholder="Ej. Drama"
              className="w-full bg-cine-secondary border border-cine-secondary-20 text-cine-secondary rounded px-3 py-2 focus:outline-none focus:border-cine-accent"
            />
          </div>
        </div>

        <div>
          <label htmlFor="create-poster" className="block text-sm text-cine-secondary-70 mb-1">
            Poster (URL)
          </label>
          <input
            id="create-poster"
            type="text"
            value={form.poster}
            onChange={(e) => handleChange('poster', e.target.value)}
            placeholder="https://..."
            className="w-full bg-cine-secondary border border-cine-secondary-20 text-cine-secondary rounded px-3 py-2 focus:outline-none focus:border-cine-accent"
          />
        </div>

        <div>
          <label htmlFor="create-plot" className="block text-sm text-cine-secondary-70 mb-1">
            Sinopsis
          </label>
          <textarea
            id="create-plot"
            value={form.plot}
            onChange={(e) => handleChange('plot', e.target.value)}
            rows={3}
            placeholder="Descripción de la película..."
            className="w-full bg-cine-secondary border border-cine-secondary-20 text-cine-secondary rounded px-3 py-2 focus:outline-none focus:border-cine-accent"
          />
        </div>

        <button
          type="submit"
          disabled={submitting || !form.title.trim()}
          className={`w-full py-2 rounded-md font-medium disabled:opacity-50 transition ${
            form.title.trim()
              ? 'bg-cine-accent text-white hover:opacity-90'
              : 'bg-cine-secondary-20 text-cine-secondary-50'
          }`}
        >
          {submitting ? 'Creando...' : 'Crear Película'}
        </button>
      </div>
    </form>
  )
}
