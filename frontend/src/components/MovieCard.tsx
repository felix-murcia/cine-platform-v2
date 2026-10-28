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

  if (!user) {
    return (
      <Link href={`/movies/${id}`} className="block">
        <div className="bg-cine-secondary/10 rounded-lg overflow-hidden border border-cine-secondary/20 hover:border-cine-accent/50 transition group">
          {poster ? (
            <img
              src={poster}
              alt={title}
              className="w-full h-64 object-cover group-hover:opacity-90 transition"
            />
          ) : (
            <div className="w-full h-64 bg-cine-secondary/20 flex items-center justify-center">
              <span className="text-cine-secondary/50">{title}</span>
            </div>
          )}
          <div className="p-3">
            <h3 className="font-semibold text-cine-secondary">{title}</h3>
            <p className="text-sm text-cine-secondary/70 mt-1">
              {year || ''} {genre ? '· ' + genre : ''}
            </p>
          </div>
        </div>
      </Link>
    )
  }

  return (
    <>
      <Link href={`/movies/${id}`} className="block">
        <div className="bg-cine-secondary/10 rounded-lg overflow-hidden border border-cine-secondary/20 hover:border-cine-accent/50 transition group">
          {poster ? (
            <img
              src={poster}
              alt={title}
              className="w-full h-64 object-cover group-hover:opacity-90 transition"
            />
          ) : (
            <div className="w-full h-64 bg-cine-secondary/20 flex items-center justify-center">
              <span className="text-cine-secondary/50">{title}</span>
            </div>
          )}
          <div className="p-3">
            <h3 className="font-semibold text-cine-secondary">{title}</h3>
            <p className="text-sm text-cine-secondary/70 mt-1">
              {year || ''} {genre ? '· ' + genre : ''}
            </p>
          </div>
        </div>
      </Link>
      <FavoriteToggle userId={user.id} mediaType="movie" mediaId={id} isFavorited={isFavorited ?? false} />
    </>
  )
}
