import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { MovieCard } from '@/components/MovieCard'

interface MovieItem {
  id: string
  title: string
  poster?: string | null
  year?: number | null
  genre?: string | null
}

interface MoviePage {
  items: MovieItem[]
  total: number
  limit: number
  offset: number
}

interface MovieListProps {
  limit?: number
  offset?: number
  genre?: string
  year?: number
  optimized_only?: boolean
}

export function useMovies({
  limit = 20,
  offset = 0,
  genre,
  year,
  optimized_only,
}: MovieListProps = {}) {
  const hasFilters = !!genre || !!year || optimized_only
  return useQuery({
    queryKey: ['movies', limit, offset, genre, year, optimized_only],
    queryFn: async () => {
      const params = new URLSearchParams({ limit: String(limit), offset: String(offset) })
      if (genre) params.set('genre', genre)
      if (year) params.set('year', String(year))
      if (optimized_only) params.set('optimized_only', 'true')
      const path = hasFilters
        ? `/catalog/movies/filter?${params.toString()}`
        : `/catalog/movies?${params.toString()}`
      const data = await apiClient.get<MoviePage>(path)
      return data
    },
  })
}

export function MovieList({
  limit = 20,
  genre,
  year,
  optimized_only,
}: MovieListProps = {}) {
  const { data, isLoading, error } = useMovies({
    limit,
    genre,
    year,
    optimized_only,
  })

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary/70">Cargando catálogo...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando el catálogo</p>
      </div>
    )
  }

  if (!data || data.items.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary/70">No hay películas disponibles</p>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
      {data.items.map((movie) => (
        <MovieCard
          key={movie.id}
          id={movie.id}
          title={movie.title}
          poster={movie.poster}
          year={movie.year}
          genre={movie.genre}
        />
      ))}
    </div>
  )
}
