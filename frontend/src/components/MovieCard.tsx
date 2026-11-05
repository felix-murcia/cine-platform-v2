"use client"

import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { FavoriteToggle } from './FavoriteToggle'
import { PosterImage } from './PosterImage'
import { dateBadgeLabel, languageBadge } from '@/lib/mediaLabels'
import { useEffect, useState, memo, useRef } from 'react'

export interface MovieCardProps {
  id: string
  imdb_id?: string | null
  title: string
  poster?: string | null
  year?: number | null
  genre?: string | null
  has_poster?: boolean
  created_at?: string | null
  language?: string | null
}

export const MovieCard = memo(function MovieCard({
  id,
  imdb_id,
  title,
  poster,
  year,
  genre,
  has_poster,
  created_at,
  language,
}: MovieCardProps) {
  const { user, isLoading: authLoading } = useAuthStore()
  const cardRef = useRef<HTMLDivElement>(null)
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
    setImgSrc(undefined)

    if (!has_poster) {
      setShouldLoad(true)
      return
    }

    if (poster) {
      setImgSrc(poster)
      setShouldLoad(true)
      return
    }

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
  const posterUrl = imgSrc || posterQuery.data || '/images/default.avif'
  const dateBadge = dateBadgeLabel(created_at)
  const langBadge = languageBadge(language)

  return (
    <Link href={`/movies/${id}`} className="block w-[200px] flex-shrink-0">
      <div
        ref={cardRef}
        data-testid="media-card"
        className="media-card flex flex-col h-full overflow-hidden"
        style={{ contain: 'layout paint style' }}
      >
        <PosterImage key={posterUrl} src={posterUrl} alt={title} className="movie-thumb" />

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

        <h3
          data-testid="media-title"
          className="movie-title truncate text-sm font-semibold leading-tight text-cine-secondary px-3"
        >
          {title}
        </h3>

        {year && (
          <p className="truncate text-sm text-cine-secondary-70 px-3 pb-3">
            {year}
            {genre ? ' · ' + genre : ''}
          </p>
        )}

        {user && !authLoading && (
          <FavoriteToggle
            userId={user.id}
            mediaType="movie"
            mediaId={id}
            isFavorited={isFavorited}
            className="absolute right-3 top-3 z-10"
          />
        )}
      </div>
    </Link>
  )
})