"use client"

import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { FavoriteToggle } from './FavoriteToggle'
import { useEffect, useState, memo, useRef } from 'react'

export interface MovieCardProps {
  id: string
  imdb_id?: string | null
  title: string
  poster?: string | null
  year?: number | null
  genre?: string | null
  has_poster?: boolean
}

export const MovieCard = memo(function MovieCard({ id, imdb_id, title, poster, year, genre, has_poster }: MovieCardProps) {
  const { user, isLoading: authLoading } = useAuthStore()
  const cardRef = useRef<HTMLDivElement>(null)
  const [isLoaded, setIsLoaded] = useState(false)
  const [shouldLoad, setShouldLoad] = useState(false)
  const [imgSrc, setImgSrc] = useState<string | undefined>(undefined)

  const favoriteQuery = useQuery({
    queryKey: ['favorite', user?.id, 'movie', id],
    queryFn: async () => {
      const data = await apiClient.get<{ favorite: boolean }>(
        `/watchlist/favorites/me/movie/${id}`
      )
      return data.favorite
    },
    enabled: !!user && !authLoading,
  })

  const posterQuery = useQuery({
    queryKey: ['movie-poster', id],
    queryFn: async () => {
      const data = await apiClient.get<{ poster: string }>(`/catalog/movies/${id}/poster`)
      if (data?.poster) {
        setImgSrc(data.poster)
      }
      return data.poster
    },
    enabled: !!has_poster && !poster && shouldLoad,
    staleTime: 1000 * 60 * 60,
    retry: 1,
  })

  useEffect(() => {
    setIsLoaded(false)
    setImgSrc(undefined)

    if (!has_poster) {
      setImgSrc("/images/default.avif")
      setShouldLoad(true)
      return
    }

    if (poster) {
      setImgSrc(poster)
      setShouldLoad(true)
      return
    }

    // has_poster=true pero poster aún no cargado: activar query para fetch
    setShouldLoad(true)
  }, [poster, has_poster, id])

  useEffect(() => {
    if (poster || !has_poster) {
      setShouldLoad(true)
      return
    }

    const el = cardRef.current
    if (!el) return

    if (typeof IntersectionObserver === 'undefined') {
      setShouldLoad(true)
      return
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setShouldLoad(true)
            observer.unobserve(entry.target)
          }
        })
      },
      { rootMargin: '200px' }
    )

    observer.observe(el)
    return () => observer.disconnect()
  }, [poster, has_poster, id])

  useEffect(() => {
    if (posterQuery.data && shouldLoad && !poster) {
      setImgSrc(posterQuery.data)
    }
  }, [posterQuery.data, poster, shouldLoad])

  const isFavorited = favoriteQuery.data ?? false
  const posterUrl = imgSrc || posterQuery.data || "/images/default.avif"

  return (
    <Link href={`/movies/${id}`} className="block w-[200px] flex-shrink-0">
      <div
        ref={cardRef}
        className="relative bg-cine-secondary-10 rounded-lg overflow-hidden border border-cine-secondary-20 hover:border-cine-accent-50 transition group flex flex-col h-full"
        style={{ contain: 'layout paint style' }}
      >
        <div className="relative w-full h-64 overflow-hidden" style={{ aspectRatio: '2 / 3', height: '256px' }}>
          <div
            className="absolute inset-0"
            style={{
              backgroundImage: "url('/images/default.avif')",
              backgroundSize: 'cover',
              backgroundPosition: 'center',
              filter: 'blur(10px)',
              transform: 'scale(1.1)',
            }}
            aria-hidden="true"
          />
          {shouldLoad && posterUrl && (
            <img
              src={posterUrl}
              alt={title}
              decoding="async"
              className={`absolute inset-0 w-full h-full object-cover transition-opacity duration-500 ${isLoaded ? 'opacity-100' : 'opacity-0'}`}
              onLoad={() => setIsLoaded(true)}
              onError={() => {
                setImgSrc("/images/default.avif")
                setIsLoaded(true)
              }}
            />
          )}
        </div>
        <div className="p-3 flex-1 flex flex-col min-h-[104px]">
          <h3 className="font-semibold text-cine-secondary line-clamp-2 mb-1">{title}</h3>
          {year && (
            <p className="text-sm text-cine-secondary-70 truncate">
              {year || ''} {genre ? '· ' + genre : ''}
            </p>
          )}
        </div>
        {user && !authLoading && (
          <FavoriteToggle
            userId={user.id}
            mediaType="movie"
            mediaId={id}
            isFavorited={isFavorited}
            className="absolute top-3 right-3 z-10"
          />
        )}
      </div>
    </Link>
  )
})