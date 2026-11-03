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
    <Link href={`/series/${id}`} className="block w-[200px] flex-shrink-0">
      <div className="relative bg-cine-secondary-10 rounded-lg overflow-hidden border border-cine-secondary-20 hover:border-cine-accent-50 transition group flex flex-col h-full">
        <img
          src={posterSrc(poster)}
          alt={name}
          className="w-full h-64 object-cover group-hover:opacity-90 transition"
        />
        <div className="p-3 flex-1 flex flex-col min-h-[104px]">
          <h3 className="font-semibold text-cine-secondary line-clamp-2 mb-1">{name}</h3>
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
  )
}
