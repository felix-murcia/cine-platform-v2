"use client"

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { FavoriteToggle } from './FavoriteToggle'

export interface MovieCardProps {
  id: string
  title: string
  poster?: string | null
  year?: number | null
  genre?: string | null
}

export function MovieCard({ id, title, poster, year, genre }: MovieCardProps) {
  const user = useAuthStore((state) => state.user)
  const [isFavorited, setIsFavorited] = useState<boolean | null>(null)

  useEffect(() => {
    if (!user) {
      setIsFavorited(null)
      return
    }
    apiClient.get(`/watchlist/favorites/${user.id}/movie/${id}`)
      .then((res: any) => setIsFavorited(!!res?.data?.favorite))
      .catch(() => setIsFavorited(null))
  }, [user, id])

  return (
    <Link href={`/movies/${id}`} className="block w-[200px] flex-shrink-0">
      <div className="relative bg-cine-secondary-10 rounded-lg overflow-hidden border border-cine-secondary-20 hover:border-cine-accent-50 transition group flex flex-col h-full">
        {poster ? (
          <img
            src={poster}
            alt={title}
            className="w-full h-64 object-cover group-hover:opacity-90 transition"
          />
        ) : (
          <div className="w-full h-64 bg-cine-secondary-20 flex items-center justify-center">
            <span className="text-cine-secondary-50">{title}</span>
          </div>
        )}
        <div className="p-3 flex-1 flex flex-col min-h-[104px]">
          <h3 className="font-semibold text-cine-secondary line-clamp-2 mb-1">{title}</h3>
          <p className="text-sm text-cine-secondary-70 truncate">
            {year || ''} {genre ? '· ' + genre : ''}
          </p>
        </div>
        {user && (
          <FavoriteToggle
            userId={user.id}
            mediaType="movie"
            mediaId={id}
            isFavorited={isFavorited ?? false}
            className="absolute top-3 right-3 z-10"
          />
        )}
      </div>
    </Link>
  )
}
