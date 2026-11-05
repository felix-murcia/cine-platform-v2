"use client"

import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { FavoriteToggle } from './FavoriteToggle'

export interface SerieCardProps {
  id: string
  name: string
  poster?: string | null
  year_start?: number | null
  genre?: string | null
}

/** Construye la URL del póster: data URL (AVIF embebido en BD) o default.avif. */
function posterSrc(poster?: string | null): string {
  if (!poster) return "/images/default.avif"
  if (poster.startsWith("data:") || poster.startsWith("/")) return poster
  return "/images/default.avif"
}

export function SerieCard({ id, name, poster, year_start, genre }: SerieCardProps) {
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

  return (
    <div className="carousel-item">
      <Link href={`/series/${id}`} className="card-gradient-wrapper block">
        <div className="media-card flex flex-col h-full">
          <img
            className="movie-thumb"
            alt={name}
            loading="lazy"
            src={posterSrc(poster)}
          />
          <div className="p-3 flex-1 flex flex-col min-h-[104px]">
            <div className="movie-title">{name}</div>
            <p className="text-sm text-cine-secondary-70 truncate">
              {year_start || ''} {genre ? '· ' + genre : ''}
            </p>
          </div>
          {user && !authLoading && (
            <FavoriteToggle
              userId={user.id}
              mediaType="serie"
              mediaId={id}
              isFavorited={isFavorited}
              className="absolute top-3 right-3 z-10"
            />
          )}
        </div>
      </Link>
    </div>
  )
}
