"use client"

import { useQuery } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { VideoPlayer } from '@/components/VideoPlayer'
import { FavoriteToggle } from '@/components/FavoriteToggle'
import { CommentList } from '@/components/CommentList'
import { CommentForm } from '@/components/CommentForm'
import Link from 'next/link'

interface MovieDetail {
  id: string
  title: string
  poster?: string | null
  year?: number | null
  genre?: string | null
  plot?: string | null
  director?: string | null
  actors?: string | null
  runtime?: number | null
  imdb_rating?: number | null
}

interface StreamSource {
  stream_url: string
  movie_id: string
  title: string
  poster?: string | null
  progress?: {
    position: number
    duration: number
    is_completed: boolean
    can_resume: boolean
  } | null
}

export function useMovieDetail(movieId: string) {
  return useQuery({
    queryKey: ['movie', movieId],
    queryFn: async () => {
      const data = await apiClient.get<MovieDetail>(`/catalog/movies/${movieId}`)
      return data
    },
    enabled: !!movieId,
  })
}

export function useStreamSource(movieId: string, userId: string | null) {
  return useQuery({
    queryKey: ['stream', movieId],
    queryFn: async () => {
      const data = await apiClient.get<StreamSource>(
        `/player/stream/movie/${movieId}?user_id=${encodeURIComponent(userId || '')}`
      )
      return data
    },
    enabled: !!movieId && !!userId,
  })
}

export function useIsFavorite(userId: string | null, mediaType: string, mediaId: string) {
  return useQuery({
    queryKey: ['favorite', userId, mediaType, mediaId],
    queryFn: async () => {
      const data = await apiClient.get<{ favorite: boolean }>(
        `/watchlist/favorites/${encodeURIComponent(userId || '')}/${encodeURIComponent(mediaType)}/${encodeURIComponent(mediaId)}`
      )
      return data.favorite
    },
    enabled: !!userId && !!mediaId,
  })
}

interface MovieDetailPageProps {
  params: { id: string }
}

export default function MovieDetailPage({ params }: MovieDetailPageProps) {
  const { id } = params
  const { user } = useAuthStore.getState()
  const userId = user?.id || null

  const movieQuery = useMovieDetail(id)
  const streamQuery = useStreamSource(id, userId)
  const favoriteQuery = useIsFavorite(userId, 'movie', id)

  if (movieQuery.isLoading || streamQuery.isLoading || favoriteQuery.isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary/70">Cargando película...</p>
      </div>
    )
  }

  if (movieQuery.error || streamQuery.error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando la película</p>
      </div>
    )
  }

  const movie = movieQuery.data
  const stream = streamQuery.data

  if (!movie) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Película no encontrada</p>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <Link href="/catalog" className="text-cine-accent hover:underline mb-6 inline-block">
        ← Volver al catálogo
      </Link>
      <div className="grid grid-cols-1 md:grid-cols-12 gap-8">
        <div className="md:col-span-4">
          {movie.poster ? (
            <img
              src={movie.poster}
              alt={movie.title}
              className="w-full rounded-lg shadow-lg"
            />
          ) : (
            <div className="w-full h-96 bg-cine-secondary/10 rounded-lg flex items-center justify-center">
              <span className="text-cine-secondary/50">{movie.title}</span>
            </div>
          )}
        </div>
        <div className="md:col-span-8">
          <h1 className="text-3xl font-bold text-cine-secondary mb-4">{movie.title}</h1>
          <p className="text-cine-secondary/70 mb-6">{movie.plot || 'Sin sinopsis disponible'}</p>
          <div className="flex gap-4 text-sm text-cine-secondary/70 mb-8">
            <span>{movie.year}</span>
            <span>{movie.genre}</span>
            <span>{movie.director}</span>
            <span>{movie.runtime} min</span>
          </div>
          <div className="mb-8">
            <h2 className="text-xl font-semibold text-cine-secondary mb-4">Reproductor</h2>
            {stream ? (
              <VideoPlayer
                streamUrl={stream.stream_url}
                poster={movie.poster}
                mediaId={id}
                mediaType="movie"
                initialTime={stream.progress?.position || 0}
              />
            ) : (
              <p className="text-cine-secondary/70">
                Inicia sesión para reproducir este contenido.
              </p>
            )}
          </div>
          {userId && favoriteQuery.data !== undefined && (
            <div className="mb-8">
              <FavoriteToggle
                userId={userId}
                mediaType="movie"
                mediaId={id}
                isFavorited={favoriteQuery.data}
              />
            </div>
          )}
          {stream.progress?.can_resume && (
            <div className="bg-cine-accent/10 border border-cine-accent/20 text-cine-accent px-4 py-3 rounded mb-6">
              <p className="text-sm">
                Puedes continuar desde el minuto {Math.floor(stream.progress.position / 60)}:{String(
                  Math.floor(stream.progress.position % 60)
                ).padStart(2, '0')}
              </p>
            </div>
          )}
          <CommentList movieId={id} />
          {userId && <CommentForm movieId={id} />}
        </div>
      </div>
    </div>
  )
}
