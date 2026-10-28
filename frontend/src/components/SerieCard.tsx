"use client"

import Link from 'next/link'
import { useEffect, useState } from 'react'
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

export function SerieCard({ id, name, poster, year_start, genre }: SerieCardProps) {
  const user = useAuthStore((state) => state.user)
  const [isFavorited, setIsFavorited] = useState<boolean | null>(null)

  useEffect(() => {
    if (!user) {
      setIsFavorited(null)
      return
    }
    apiClient.get(`/watchlist/favorites/${user.id}/serie/${id}`)
      .then((res: any) => setIsFavorited(!!res?.data?.favorite))
      .catch(() => setIsFavorited(null))
  }, [user, id])

  if (!user) {
    return (
      <Link href={`/series/${id}`} className="block">
        <div className="bg-cine-secondary-10 rounded-lg overflow-hidden border border-cine-secondary-20 hover:border-cine-accent-50 transition group">
          {poster ? (
            <img
              src={poster}
              alt={name}
              className="w-full h-64 object-cover group-hover:opacity-90 transition"
            />
          ) : (
            <div className="w-full h-64 bg-cine-secondary-20 flex items-center justify-center">
              <span className="text-cine-secondary-50">{name}</span>
            </div>
          )}
          <div className="p-3">
            <h3 className="font-semibold text-cine-secondary">{name}</h3>
            <p className="text-sm text-cine-secondary-70 mt-1">
              {year_start || ''} {genre ? '· ' + genre : ''}
            </p>
          </div>
        </div>
      </Link>
    )
  }

  return (
    <>
      <Link href={`/series/${id}`} className="block">
        <div className="bg-cine-secondary-10 rounded-lg overflow-hidden border border-cine-secondary-20 hover:border-cine-accent-50 transition group">
          {poster ? (
            <img
              src={poster}
              alt={name}
              className="w-full h-64 object-cover group-hover:opacity-90 transition"
            />
          ) : (
            <div className="w-full h-64 bg-cine-secondary-20 flex items-center justify-center">
              <span className="text-cine-secondary-50">{name}</span>
            </div>
          )}
          <div className="p-3">
            <h3 className="font-semibold text-cine-secondary">{name}</h3>
            <p className="text-sm text-cine-secondary-70 mt-1">
              {year_start || ''} {genre ? '· ' + genre : ''}
            </p>
          </div>
        </div>
      </Link>
      <FavoriteToggle userId={user.id} mediaType="serie" mediaId={id} isFavorited={isFavorited ?? false} />
    </>
  )
}
