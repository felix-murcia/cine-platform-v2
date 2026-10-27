"use client"

import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { apiClient } from '@/lib/api'
import Link from 'next/link'

interface MovieItem {
  id: string
  title: string
  poster?: string | null
  year?: number | null
  genre?: string | null
}

interface MoviePage {
  items: MovieItem[]
  total: number
  limit: number
  offset: number
}

export function useAdminMovies() {
  return useQuery({
    queryKey: ['admin-movies'],
    queryFn: async () => {
      return apiClient.get<MoviePage>(`/catalog/movies?limit=50&offset=0`)
    },
  })
}

interface AdminMovieCardProps {
  movie: MovieItem
  onDelete: (id: string) => void
}

function AdminMovieCard({ movie, onDelete }: AdminMovieCardProps) {
  const [deleting, setDeleting] = useState(false)

  const handleDelete = async () => {
    if (window.confirm(`¿Eliminar "${movie.title}"?`)) {
      setDeleting(true)
      try {
        await onDelete(movie.id)
      } finally {
        setDeleting(false)
      }
    }
  }

  return (
    <div className="bg-cine-secondary/10 rounded-lg overflow-hidden border border-cine-secondary/20 flex flex-col h-full">
      <Link href={`/movies/${movie.id}`} className="block">
        {movie.poster ? (
          <img
            src={movie.poster}
            alt={movie.title}
            className="w-full h-64 object-cover"
          />
        ) : (
          <div className="w-full h-64 bg-cine-secondary/20 flex items-center justify-center">
            <span className="text-cine-secondary/50">{movie.title}</span>
          </div>
        )}
      </Link>
      <div className="p-3 flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-cine-secondary">{movie.title}</h3>
          <p className="text-xs text-cine-secondary/60">
            {movie.year || ''} {movie.genre ? '· ' + movie.genre : ''}
          </p>
        </div>
        <button
          onClick={handleDelete}
          disabled={deleting}
          className="text-xs text-red-500 hover:text-red-400 font-medium"
        >
          {deleting ? 'Eliminando...' : 'Eliminar'}
        </button>
      </div>
    </div>
  )
}

export function AdminMovieList() {
  const { data, isLoading, error } = useAdminMovies()

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary/70">Cargando películas...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando películas</p>
      </div>
    )
  }

  const items = data?.items ?? []

  const handleDelete = async (movieId: string) => {
    await apiClient.delete(`/catalog/movies/${movieId}`)
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex items-center justify-between mb-8">
        <h1 className="text-3xl font-bold text-cine-secondary">Administrar Películas</h1>
        <Link
          href="/admin/movies/create"
          className="bg-cine-accent text-white px-6 py-3 rounded-md font-medium hover:opacity-90 transition"
        >
          + Nueva película
        </Link>
      </div>
      {items.length === 0 ? (
        <p className="text-cine-secondary/70">No hay películas</p>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
          {items.map((movie) => (
            <AdminMovieCard
              key={movie.id}
              movie={movie}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}
    </div>
  )
}
