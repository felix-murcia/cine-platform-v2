"use client"

import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { VideoPlayer } from '@/components/VideoPlayer'
import { CommentList } from '@/components/CommentList'
import { CommentForm } from '@/components/CommentForm'
import { useStreamSource } from '@/hooks/useStreamSource'
import Link from 'next/link'

interface MovieDetail {
  id: string
  imdb_id?: string | null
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

/** Construye la URL del póster: si es una URL externa (IMDb), se sirve vía proxy del backend. */
function posterSrc(poster?: string | null, imdb_id?: string | null): string {
  if (!poster) return '/images/default.avif'
  if (poster.startsWith('data:') || poster.startsWith('/')) return poster
  if (imdb_id && poster.startsWith('http')) {
    return `/api/v1/poster/${imdb_id}`
  }
  return poster
}

function formatYear(year?: number | null): string {
  if (!year) return ''
  const y = Number(year)
  const finalYear = ((y - 1) % 100) + 1
  if (finalYear < 50) return `${Math.floor((y - 1) / 100) + 1}0s`
  return `${finalYear}0s`
}

interface MovieDetailPageProps {
  params: { id: string }
}

export default function MovieDetailPage({ params }: MovieDetailPageProps) {
  const { id } = params
  const meQuery = useQuery({
    queryKey: ['me'],
    queryFn: async () => {
      return apiClient.get<{
        id: string
        email: string
        username: string
        role: string
        avatar_url?: string | null
      }>('/users/auth/me')
    },
    retry: false,
  })
  const user = meQuery.data
  const currentUser = user ? { id: user.id, role: user.role } : undefined
  const userId = user?.id || null
  const authLoading = meQuery.isLoading

  const movieQuery = useQuery({
    queryKey: ['movie', id],
    queryFn: async () => {
      const data = await apiClient.get<MovieDetail>(`/catalog/movies/${id}`)
      return data
    },
    enabled: !!id,
  })

  const streamQuery = useStreamSource(id)

  const favoriteQuery = useQuery({
    queryKey: ['favorite', 'movie', id],
    queryFn: async () => {
      const data = await apiClient.get<{ favorite: boolean }>(
        `/watchlist/favorites/me/movie/${encodeURIComponent(id)}`
      )
      return data.favorite
    },
    enabled: !!userId,
  })

  if (
    authLoading ||
    movieQuery.isLoading ||
    streamQuery.isLoading ||
    favoriteQuery.isLoading
  ) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando película...</p>
      </div>
    )
  }

  if (movieQuery.error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando la película</p>
      </div>
    )
  }

  if (!movieQuery.data) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Película no encontrada</p>
      </div>
    )
  }

  const movie = movieQuery.data
  const stream = streamQuery.data

  const posterImgSrc = posterSrc(movie.poster, movie.imdb_id)
  const metaItems = [
    movie.year ? formatYear(movie.year) : null,
    movie.genre || null,
    movie.director || null,
    movie.runtime ? `${movie.runtime} min` : null,
  ].filter(Boolean) as string[]

  const genres = movie.genre ? [movie.genre].filter(Boolean) : []
  const actors = movie.actors ? String(movie.actors).split(',').map(s => s.trim()).slice(0, 8).join(', ') : ''

  return (
    <div className="play-container">
      <Link href="/catalog" className="text-cine-accent hover:underline mb-6 inline-block">
        ← Volver al catálogo
      </Link>

      {/* Video section (includes like/watchlist/cast/subtitle sync controls) */}
      <section className="video-section">
        <div className="play-video-wrapper" data-testid="video-wrapper">
          <h1 className="play-title">{movie.title}</h1>
          {stream ? (
            <VideoPlayer
              streamUrl={stream.stream_url}
              poster={movie.poster}
              imdb_id={movie.imdb_id}
              mediaId={id}
              mediaType="movie"
              initialTime={stream.progress?.position || 0}
            />
          ) : (
            <div className="aspect-video flex items-center justify-center rounded-lg bg-black text-cine-secondary-40 h-full w-full">
              Inicia sesión para reproducir
            </div>
          )}
        </div>
      </section>

      {/* Movie info section */}
      <section className="play-info">
        <div className="info-header">
          {movie.poster && <img src={posterImgSrc} alt={movie.title} className="play-meta-image" />}

          <div className="play-meta-info">
            <h2 className="play-meta-name">{movie.title}</h2>
            {movie.year ? <span className="play-meta-year">{formatYear(movie.year)}</span> : null}
            {movie.imdb_rating ? (
              <span className="play-rating-badge">⭐ {movie.imdb_rating}</span>
            ) : null}
          </div>
        </div>

        {/* Meta row: year · genre · director · runtime */}
        {metaItems.length > 0 && (
          <div className="play-meta-row">
            {metaItems.map((item, i) => (
              <span key={i} className="play-meta-label">{item}</span>
            ))}
          </div>
        )}

        {/* Genre tags */}
        {genres.length > 0 && (
          <div className="play-genres">
            {genres.map((g, i) => (
              <span key={i} className="play-genre-tag">{g}</span>
            ))}
          </div>
        )}

        {/* Cast */}
        {actors && (
          <div className="play-cast">
            <div className="play-cast-list">
              {actors.split(',').map((actor, i) => (
                <span key={i} className="play-cast-item">{actor}</span>
              ))}
            </div>
          </div>
        )}

        {/* Plot */}
        {movie.plot && (
          <div className="play-plot">{movie.plot}</div>
        )}

        {/* Details grid */}
        <div className="play-details-grid">
          <div className="play-detail-card">
            <div className="play-detail-label">Director</div>
            <div className="play-detail-value">{movie.director || '—'}</div>
          </div>
          <div className="play-detail-card">
            <div className="play-detail-label">Actores</div>
            <div className="play-detail-value">{actors ? actors.replace(/, /g, ', ') : '—'}</div>
          </div>
          <div className="play-detail-card">
            <div className="play-detail-label">Duración</div>
            <div className="play-detail-value">{movie.runtime ? `${movie.runtime} min` : '—'}</div>
          </div>
          {movie.imdb_rating && (
            <div className="play-detail-card">
              <div className="play-detail-label">Puntuación IMDb</div>
              <div className="play-detail-value">{movie.imdb_rating.toFixed(1)}</div>
            </div>
          )}
        </div>

        {/* Resume hint */}
        {stream?.progress?.can_resume && (
          <div className="bg-cine-accent-10 border border-cine-accent-20 text-cine-accent px-4 py-3 rounded mb-6">
            <p className="text-sm">
              Puedes continuar desde{' '}
              {Math.floor((stream.progress?.position || 0) / 60)}:{String(
                Math.floor((stream.progress?.position || 0) % 60)
              ).padStart(2, '0')}
            </p>
          </div>
        )}
      </section>

      {/* Comments */}
      <section className="play-comments">
        <CommentList movieId={id} currentUser={currentUser} />
        {userId && <CommentForm movieId={id} />}
      </section>
    </div>
  )
}
