"use client"

import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { FavoriteToggle } from './FavoriteToggle'
import { PosterImage } from './PosterImage'
import { WatchedBadge } from './WatchedBadge'
import { dateBadgeLabel, languageBadge } from '@/lib/mediaLabels'
import { usePoster } from '@/hooks/usePoster'
import { useEffect, useState, memo, useRef, ReactNode } from 'react'
import styles from './MovieCard.module.css'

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
  /** Estado de favorito resuelto por el contenedor (evita N+1). */
  favorite?: boolean
  /** Indica si el usuario ya vio (completó) esta película. */
  is_watched?: boolean
  /** Porcentaje visto de una película a medias; 0 si no lo está. */
  progress_percent?: number
  /** Tipo de medio para generar el enlace correcto. */
  mediaType?: 'movie' | 'serie'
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
  favorite,
  is_watched = false,
  progress_percent = 0,
  mediaType = 'movie',
}: MovieCardProps) {
  const { user, isLoading: authLoading } = useAuthStore()
  const cardRef = useRef<HTMLDivElement>(null)
  const [shouldLoad, setShouldLoad] = useState(false)

  const favoriteQuery = useQuery({
    queryKey: ['favorite', user?.id, 'movie', id],
    queryFn: async () => {
      const data = await apiClient.get<{ favorite: boolean }>(
        `/watchlist/favorites/me/movie/${id}`
      )
      return data.favorite
    },
    enabled: favorite === undefined && !!user && !authLoading,
  })

  // Cargar póster con cache (hook dedicado)
  const { blobUrl, isLoading: posterLoading } = usePoster({
    id,
    hasPoster: !!has_poster,
    posterUrl: poster,
    shouldLoad,
  })

  const isFavorited = favorite ?? favoriteQuery.data ?? false
  const dateBadge = dateBadgeLabel(created_at)
  const langBadge = languageBadge(language)

  // IntersectionObserver para lazy loading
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

  // Date badge class mapping
  const dateBadgeClass = dateBadge
    ? dateBadge.className === 'hoy'
      ? styles.dateBadgeHoy
      : dateBadge.className === 'ayer'
      ? styles.dateBadgeAyer
      : styles.dateBadgeSemana
    : null

  // Language badge class
  const langBadgeClass = langBadge ? styles.langBadge : null

  const badgeOverlay = (
    <>
      {dateBadge && (
        <span
          data-testid="date-badge"
          className={`${styles.dateBadge} ${dateBadgeClass}`}
        >
          {dateBadge.text}
        </span>
      )}
      {langBadge && langBadgeClass && (
        <span
          data-testid="lang-badge"
          className={langBadgeClass}
        >
          {langBadge.text}
        </span>
      )}
      <WatchedBadge isWatched={is_watched} variant="compact" />
    </>
  )

  const href = mediaType === 'serie' ? `/series/${id}` : `/movies/${id}`

  return (
    <Link href={href} className={styles.cardLink}>
      <div
        ref={cardRef}
        data-testid="media-card"
        className={styles.card}
      >
        <div className={styles.posterWrapper}>
          <PosterImage
            key={blobUrl || 'default'}
            src={blobUrl || '/images/default.avif'}
            alt={title}
            className={styles.poster}
            overlay={badgeOverlay}
          />
        </div>

        {progress_percent > 0 && (
          <div
            className={styles.progressTrack}
            role="progressbar"
            aria-label="Película a medias"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress_percent}
          >
            <div
              className={styles.progressFill}
              style={{ width: `${progress_percent}%` }}
            />
          </div>
        )}

        <div className={styles.titleRow}>
          <h3
            data-testid="media-title"
            className={styles.title}
            title={title}
          >
            {title}
          </h3>
          {mediaType === 'serie' && year && <span className={styles.year} data-testid="media-year">({year})</span>}
        </div>

        {user && !authLoading && (
          <FavoriteToggle
            userId={user.id}
            mediaType={mediaType}
            mediaId={id}
            isFavorited={isFavorited}
          />
        )}
      </div>
    </Link>
  )
})