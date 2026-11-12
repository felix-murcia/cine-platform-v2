"use client"

import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { FavoriteToggle } from './FavoriteToggle'
import { PosterImage } from './PosterImage'
import { dateBadgeLabel, languageBadge } from '@/lib/mediaLabels'

export interface SerieCardProps {
  id: string
  name: string
  poster?: string | null
  year_start?: number | null
  genre?: string | null
  created_at?: string | null
  language?: string | null
  /** Estado de favorito resuelto por el contenedor (evita N+1). */
  favorite?: boolean
}

/** Construye la URL del póster: data URL, URL local, URL remota HTTPS o default.avif. */
function posterSrc(poster?: string | null): string {
  if (!poster) return '/images/default.avif'
  if (poster.startsWith('data:') || poster.startsWith('/') || poster.startsWith('https://')) return poster
  return '/images/default.avif'
}

export function SerieCard({ id, name, poster, year_start, genre, created_at, language, favorite }: SerieCardProps) {
  const { user, isLoading: authLoading } = useAuthStore()

  const favoriteQuery = useQuery({
    queryKey: ['favorite', user?.id, 'serie', id],
    queryFn: async () => {
      const data = await apiClient.get<{ favorite: boolean }>(
        `/watchlist/favorites/me/serie/${id}`
      )
      return data.favorite
    },
    enabled: favorite === undefined && !!user && !authLoading,
  })

  const isFavorited = favorite ?? favoriteQuery.data ?? false
  const dateBadge = dateBadgeLabel(created_at)
  const langBadge = languageBadge(language)

  const badgeOverlay = (
    <>
      {dateBadge && (
        <span
          data-testid="date-badge"
          className={`new-badge ${dateBadge.className}`}
        >
          {dateBadge.text}
        </span>
      )}
      {langBadge && (
        <span
          data-testid="lang-badge"
          className={`lang-badge ${langBadge.className}`}
        >
          {langBadge.text}
        </span>
      )}
    </>
  )

  return (
    <div className="carousel-item" style={{ width: '200px', flexShrink: 0 }}>
      <Link href={`/series/${id}`} className="card-gradient-wrapper block">
        <div
          data-testid="media-card"
          className="media-card flex flex-col h-full overflow-hidden"
        >
          <PosterImage src={posterSrc(poster)} alt={name} className="movie-thumb" overlay={badgeOverlay} />

          <div
            data-testid="media-title"
            className="movie-title truncate text-sm font-semibold leading-tight text-cine-secondary px-3"
          >
            {name}
          </div>

          {user && !authLoading && (
            <FavoriteToggle
              userId={user.id}
              mediaType="serie"
              mediaId={id}
              isFavorited={isFavorited}
              className="absolute right-3 top-3 z-10"
            />
          )}
        </div>
      </Link>
    </div>
  )
}