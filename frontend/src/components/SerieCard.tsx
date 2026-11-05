"use client"

import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { FavoriteToggle } from './FavoriteToggle'
import { PosterImage } from './PosterImage'
import { dateBadgeLabel } from '@/lib/mediaLabels'

export interface SerieCardProps {
  id: string
  name: string
  poster?: string | null
  year_start?: number | null
  genre?: string | null
  created_at?: string | null
}

/** Construye la URL del póster: data URL (AVIF embebido en BD) o default.avif. */
function posterSrc(poster?: string | null): string {
  if (!poster) return '/images/default.avif'
  if (poster.startsWith('data:') || poster.startsWith('/')) return poster
  return '/images/default.avif'
}

export function SerieCard({ id, name, poster, year_start, genre, created_at }: SerieCardProps) {
  const { user, isLoading: authLoading } = useAuthStore()

  const favoriteQuery = useQuery({
    queryKey: ['favorite', user?.id, 'serie', id],
    queryFn: async () => {
      const data = await apiClient.get<{ favorite: boolean }>(
        `/watchlist/favorites/me/serie/${id}`
      )
      return data.favorite
    },
    enabled: !!user && !authLoading,
  })

  const isFavorited = favoriteQuery.data ?? false
  const dateBadge = dateBadgeLabel(created_at)

  return (
    <div className="carousel-item">
      <Link href={`/series/${id}`} className="card-gradient-wrapper block">
        <div data-testid="media-card" className="media-card flex h-full flex-col">
          <PosterImage src={posterSrc(poster)} alt={name} />

          <div
            data-testid="card-body"
            className="flex h-[104px] flex-col gap-1 overflow-hidden p-3"
          >
            <div
              data-testid="media-title"
              className="line-clamp-2 text-sm font-semibold leading-tight text-cine-secondary"
            >
              {name}
            </div>

            {dateBadge && (
              <span
                data-testid="date-badge"
                className={`new-badge ${dateBadge.className}`}
              >
                {dateBadge.text}
              </span>
            )}

            {year_start && (
              <p className="truncate text-sm text-cine-secondary-70">
                {year_start}
                {genre ? ' · ' + genre : ''}
              </p>
            )}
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
