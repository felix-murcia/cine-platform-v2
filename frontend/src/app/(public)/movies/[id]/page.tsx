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
  const genres = movie.genre ? String(movie.genre).split(',').map(g => g.trim()).filter(Boolean) : []
  const actors = movie.actors ? String(movie.actors).split(',').map(s => s.trim()).slice(0, 8) : []

  const canResume = stream?.progress?.can_resume
  const resumePosition = stream?.progress?.position || 0

  return (
    <div className="play-container">
      <Link href="/catalog" className="text-cine-accent hover:underline mb-6 inline-block">
        ← Volver al catálogo
      </Link>

      {/* Video section: title row + video wrapper with controls overlay */}
      <section className="video-section">
        <div className="movie-title-row">
          <h1 className="movie-title">{movie.title}</h1>
        </div>
        {stream ? (
          <VideoPlayer
            streamUrl={stream.stream_url}
            poster={movie.poster}
            imdb_id={movie.imdb_id}
            mediaId={id}
            mediaType="movie"
            initialTime={canResume ? resumePosition : 0}
            title={movie.title}
          />
        ) : (
          <div className="aspect-video flex items-center justify-center rounded-lg bg-black text-cine-secondary-40">
            Inicia sesión para reproducir
          </div>
        )}
      </section>

      {/* Movie info section */}
      <section className="movie-info">
        <div className="info-header">
          {movie.poster && (
            <img
              src={posterImgSrc}
              alt={movie.title}
              className="movie-poster"
              loading="lazy"
            />
          )}
          <div className="movie-header">
            <h2 className="movie-title">{movie.title}</h2>
            {movie.year && <span className="movie-year">({movie.year})</span>}

            {/* Meta row: runtime · rating */}
            <div className="movie-meta">
              {movie.runtime && <span className="meta-item">{movie.runtime} min</span>}
              {movie.imdb_rating && (
                <span className="meta-item rating">⭐ {movie.imdb_rating.toFixed(1)}</span>
              )}
            </div>

            {/* Genre tags */}
            {genres.length > 0 && (
              <div className="genres">
                {genres.map((g) => (
                  <span key={g} className="genre-tag">{g}</span>
                ))}
              </div>
            )}

            {/* Plot */}
            {movie.plot && <p className="plot">{movie.plot}</p>}
          </div>
        </div>

        {/* Details grid */}
        <div className="info-divider" />
        <div className="details-grid">
          <div className="detail-card">
            <div className="detail-label">Director</div>
            <div className="detail-value">{movie.director || '—'}</div>
          </div>
          <div className="detail-card">
            <div className="detail-label">Actores</div>
            <div className="detail-value">
              {actors.length > 0 ? actors.join(', ') : '—'}
            </div>
          </div>
          <div className="detail-card">
            <div className="detail-label">Duración</div>
            <div className="detail-value">
              {movie.runtime ? `${movie.runtime} min` : '—'}
            </div>
          </div>
          {movie.imdb_rating && (
            <div className="detail-card">
              <div className="detail-label">Puntuación IMDb</div>
              <div className="detail-value">{movie.imdb_rating.toFixed(1)}</div>
            </div>
          )}
        </div>

        {/* Cast */}
        {actors.length > 0 && (
          <>
            <div className="info-divider" />
            <div className="cast-section">
              <h3 className="cast-title">Reparto</h3>
              <div className="cast-list">
                {actors.map((actor, i) => (
                  <span key={i} className="cast-item">{actor}</span>
                ))}
              </div>
            </div>
          </>
        )}

        {/* Resume hint */}
        {canResume && (
          <div className="bg-cine-accent-10 border border-cine-accent-20 text-cine-accent px-4 py-3 rounded mb-6">
            <p className="text-sm">
              Puedes continuar desde{' '}
              {Math.floor(resumePosition / 60)}:{String(Math.floor(resumePosition % 60)).padStart(2, '0')}
            </p>
          </div>
        )}
      </section>

      {/* Comments */}
      <section className="comments-section">
        <CommentList movieId={id} currentUser={currentUser} />
        {userId && <CommentForm movieId={id} />}
      </section>
    </div>
  )
}
