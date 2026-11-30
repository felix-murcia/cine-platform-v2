"use client"

import { useState, useRef, useEffect, useCallback, useTransition } from 'react'
import { useInfiniteQuery } from '@tanstack/react-query'
import { LIST_STALE_MS } from '@/lib/listStaleTime'
import { apiClient } from '@/lib/api'
import { useFavoriteIds } from '@/hooks/useFavoriteIds'
import { MovieCard } from './MovieCard'
import { clsx } from 'clsx'
import styles from './SeriesGrid.module.css'

interface SerieItem {
  id: string
  name: string
  year_start?: number | null
  year_end?: number | null
  genre?: string | null
  poster?: string | null
  thumbnail?: string | null
  imdb_rating?: number | null
  total_seasons?: number | null
  created_at?: string | null
  is_watched?: boolean
}

interface SeriePage {
  items: SerieItem[]
  total: number
  limit: number
  offset: number
}

interface SeriesGridProps {
  endpoint?: string
  initialSort?: 'name' | 'year_start' | 'created_at'
  initialSortDir?: 'asc' | 'desc'
}

const DEFAULT_PAGE_SIZE = 20

const SORT_OPTIONS = [
  { value: 'name_asc', label: 'Nombre A-Z' },
  { value: 'name_desc', label: 'Nombre Z-A' },
  { value: 'year_start_desc', label: 'Año ↓' },
  { value: 'year_start_asc', label: 'Año ↑' },
  { value: 'created_at_desc', label: 'Últimas añadidas' },
  { value: 'created_at_asc', label: 'Más antiguas' },
] as const

type SortValue = (typeof SORT_OPTIONS)[number]['value']

function parseSortValue(value: SortValue): { field: string; dir: 'asc' | 'desc' } {
  const lastUnderscore = value.lastIndexOf('_')
  const field = value.slice(0, lastUnderscore)
  const dir = value.slice(lastUnderscore + 1) as 'asc' | 'desc'
  return { field, dir }
}

export function SeriesGrid({
  endpoint = '/catalog/series',
  initialSort = 'created_at',
  initialSortDir = 'desc',
}: SeriesGridProps = {}) {
  const { favoriteIds } = useFavoriteIds('serie')
  const [isPending, startTransition] = useTransition()
  const [sortValue, setSortValue] = useState<SortValue>(
    `${initialSort}_${initialSortDir}` as SortValue
  )

  const { field: sortField, dir: sortDir } = parseSortValue(sortValue)

  const sentinelRef = useRef<HTMLDivElement>(null)

  const {
    data,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
    isLoading,
    error,
  } = useInfiniteQuery<SeriePage, Error>({
    staleTime: LIST_STALE_MS,
    queryKey: ['series-grid', endpoint, sortField, sortDir],
    initialPageParam: 0,
    getNextPageParam: (lastPage) => {
      const nextOffset = lastPage.offset + lastPage.limit
      return nextOffset < lastPage.total ? nextOffset : undefined
    },
    queryFn: async ({ pageParam }) => {
      const params = new URLSearchParams({
        limit: String(DEFAULT_PAGE_SIZE),
        offset: String(pageParam),
        sort: sortField,
        dir: sortDir,
      })
      return await apiClient.get<SeriePage>(`${endpoint}?${params}`)
    },
  })

  // Flatten all pages into a single array and deduplicate by id.
  // Two pages can share an item id when the backend order isn't total.
  const allSeries = data?.pages.flatMap((page) => page.items) ?? []
  const series = Array.from(new Map(allSeries.map((s) => [s.id, s])).values())

  // Intersection Observer for infinite scroll
  const observerRef = useRef<IntersectionObserver | null>(null)

  const observeSentinel = useCallback(() => {
    if (!sentinelRef.current || !hasNextPage || isFetchingNextPage) return

    if (observerRef.current) {
      observerRef.current.disconnect()
    }

    observerRef.current = new IntersectionObserver(
      (entries) => {
        const first = entries[0]
        if (first.isIntersecting && hasNextPage && !isFetchingNextPage) {
          fetchNextPage()
        }
      },
      { rootMargin: '200px' }
    )

    observerRef.current.observe(sentinelRef.current)
  }, [hasNextPage, isFetchingNextPage, fetchNextPage])

  useEffect(() => {
    observeSentinel()
    return () => {
      observerRef.current?.disconnect()
    }
  }, [observeSentinel])

  if (isLoading) {
    return (
      <div className={styles.container} data-testid="series-grid-container">
        <div className={styles.loading}>Cargando...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className={styles.container} data-testid="series-grid-container">
        <div className={styles.error}>Error al cargar series</div>
      </div>
    )
  }

  return (
    <div className={styles.container} data-testid="series-grid-container">
      {/* Sort Toolbar */}
      <div className={styles.controls} data-testid="sort-toolbar">
        <label htmlFor="sort-select-series" className={styles.sortLabel}>
          Ordenar por:
        </label>
        <select
          id="sort-select-series"
          data-testid="sort-select"
          value={sortValue}
          onChange={(e) => setSortValue(e.target.value as SortValue)}
          className={styles.sortSelect}
        >
          {SORT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {/* Grid */}
      <div
        className={styles.grid}
        data-testid="series-grid"
        role="list"
        aria-label="Series"
      >
        {series.map((serie) => (
          <div key={serie.id} role="listitem">
            <MovieCard
              id={serie.id}
              title={serie.name}
              year={serie.year_start}
              genre={serie.genre}
              has_poster={!!serie.poster || !!serie.thumbnail}
              poster={serie.poster || serie.thumbnail}
              created_at={serie.created_at}
              is_watched={serie.is_watched}
              favorite={favoriteIds.has(serie.id)}
              mediaType="serie"
            />
          </div>
        ))}

        {series.length === 0 && (
          <div className={styles.emptyState} role="status">
            No hay series para mostrar
          </div>
        )}

        {/* Sentinel for infinite scroll */}
        <div
          ref={sentinelRef}
          data-testid="infinite-scroll-sentinel"
          style={{ height: '20px' }}
          aria-hidden="true"
        />

        {/* Loading indicator when fetching next page */}
        {isFetchingNextPage && (
          <div className={styles.loadingSentinel} data-testid="loading-sentinel" role="status" aria-live="polite">
            <div className={styles.spinner} />
            <span>Cargando más series...</span>
          </div>
        )}

        {/* End of list indicator */}
        {!hasNextPage && series.length > 0 && (
          <div className={styles.endMessage} role="status">
            Fin de la lista
          </div>
        )}
      </div>
    </div>
  )
}