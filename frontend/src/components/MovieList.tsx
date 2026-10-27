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

export function useMovies(limit = 20, offset = 0) {
  return useQuery({
    queryKey: ['movies', limit, offset],
    queryFn: async () => {
      const data = await apiClient.get<MoviePage>(
        `/catalog/movies?limit=${limit}&offset=${offset}`
      )
      return data
    },
  })
}

interface MovieListProps {
  limit?: number
}

export function MovieList({ limit = 20 }: MovieListProps = {}) {
  const { data, isLoading, error } = useMovies(limit, 0)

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
