"use client"

import { useState, useRef, useEffect, useCallback, useTransition } from 'react'
import { useInfiniteQuery } from '@tanstack/react-query'
import { LIST_STALE_MS } from '@/lib/listStaleTime'
import { apiClient } from '@/lib/api'
import { useFavoriteIds } from '@/hooks/useFavoriteIds'
import { MovieCard } from './MovieCard'
import { clsx } from 'clsx'
import styles from './MovieGrid.module.css'

interface MovieItem {
  id: string
  imdb_id?: string | null
  title: string
  year?: number | null
  genre?: string | null
  has_poster?: boolean
  poster?: string | null
  language?: string | null
  created_at?: string | null
  is_watched?: boolean
  progress_percent?: number
}

interface MoviePage {
  items: MovieItem[]
  total: number
  limit: number
  offset: number
}

interface MovieGridProps {
  /** Endpoint path for fetching movies (e.g., '/catalog/movies') */
  endpoint?: string
  /** Initial sort field */
  initialSort?: 'title' | 'year' | 'created_at'
  /** Initial sort direction */
  initialSortDir?: 'asc' | 'desc'
}

const DEFAULT_PAGE_SIZE = 20

const SORT_OPTIONS = [
  { value: 'title_asc', label: 'Título A-Z' },
  { value: 'title_desc', label: 'Título Z-A' },
  { value: 'year_desc', label: 'Año (más reciente)' },
  { value: 'year_asc', label: 'Año (más antiguo)' },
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

export function MovieGrid({
  endpoint = '/catalog/movies',
  initialSort = 'created_at',
  initialSortDir = 'desc',
}: MovieGridProps = {}) {
  const { favoriteIds } = useFavoriteIds('movie')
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
  } = useInfiniteQuery<MoviePage, Error>({
    staleTime: LIST_STALE_MS,
    queryKey: ['movies-grid', endpoint, sortField, sortDir],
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
      return await apiClient.get<MoviePage>(`${endpoint}?${params}`)
    },
  })

  // Flatten all pages into a single array and deduplicate by id.
  // Two pages can share an item id when the backend order isn't total
  // (duplicate imdb_id / tie on sort key). Keep the first occurrence.
  const allMovies = data?.pages.flatMap((page) => page.items) ?? []
  const movies = Array.from(new Map(allMovies.map((m) => [m.id, m])).values())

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

  // Reset to first page when sort changes
  useEffect(() => {
    // TanStack Query automatically refetches when queryKey changes
  }, [sortField, sortDir])

  const goToPage = () => {
    // No-op: pagination removed in favor of infinite scroll
  }

  if (isLoading) {
    return (
      <div className={styles.container} data-testid="movie-grid-container">
        <div className={styles.loading}>Cargando...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className={styles.container} data-testid="movie-grid-container">
        <div className={styles.error}>Error al cargar películas</div>
      </div>
    )
  }

  return (
    <div className={styles.container} data-testid="movie-grid-container">
      {/* Sort Toolbar */}
      <div className={styles.controls} data-testid="sort-toolbar">
        <label htmlFor="sort-select" className={styles.sortLabel}>
          Ordenar por:
        </label>
        <select
          id="sort-select"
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
        data-testid="movie-grid"
        role="list"
        aria-label="Películas"
      >
        {movies.map((movie) => (
          <div key={movie.id} role="listitem">
            <MovieCard
              id={movie.id}
              imdb_id={movie.imdb_id}
              title={movie.title}
              year={movie.year}
              genre={movie.genre}
              has_poster={movie.has_poster}
              poster={movie.poster}
              language={movie.language}
              created_at={movie.created_at}
              is_watched={movie.is_watched}
              progress_percent={movie.progress_percent}
              favorite={favoriteIds.has(movie.id)}
            />
          </div>
        ))}

        {movies.length === 0 && (
          <div className={styles.emptyState} role="status">
            No hay películas para mostrar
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
            <span>Cargando más películas...</span>
          </div>
        )}

        {/* End of list indicator */}
        {!hasNextPage && movies.length > 0 && (
          <div className={styles.endMessage} role="status">
            Fin de la lista
          </div>
        )}
      </div>
    </div>
  )
}