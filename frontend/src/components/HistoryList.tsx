import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { HistoryCard } from '@/components/HistoryCard'

interface ProgressItem {
  id: string
  user_id: string
  media_type: string
  media_id: string
  position: number
  duration: number
  is_completed: boolean
  watch_count: number
}

interface MovieDetailLite {
  id: string
  title: string
  poster?: string | null
}

export function useWatchHistory(userId: string) {
  return useQuery({
    queryKey: ['watch-history', userId],
    queryFn: async () => {
      return apiClient.get<ProgressItem[]>(`/player/progress/${userId}`)
    },
    enabled: !!userId,
  })
}

export function useMovieDetailLite(mediaId: string) {
  return useQuery({
    queryKey: ['movie-lite', mediaId],
    queryFn: async () => {
      return apiClient.get<MovieDetailLite>(`/catalog/movies/${mediaId}`)
    },
    enabled: !!mediaId,
  })
}

interface HistoryListProps {
  userId: string
}

export function HistoryList({ userId }: HistoryListProps) {
  const { data: history, isLoading, error } = useWatchHistory(userId)

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary/70">Cargando historial...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando historial</p>
      </div>
    )
  }

  if (!history || history.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <p className="text-cine-secondary/70 mb-4">No hay historial de reproducción</p>
        <a
          href="/catalog"
          className="bg-cine-accent text-white px-6 py-3 rounded inline-block"
        >
          Ir al catálogo
        </a>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold text-cine-secondary mb-8">Historial de reproducción</h1>
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-6">
        {history.map((item) => (
          <div key={item.id} className="flex flex-col h-full">
            <HistoryMovieItem key={item.media_id} item={item} userId={userId} />
          </div>
        ))}
      </div>
    </div>
  )
}

function HistoryMovieItem({
  item,
  userId,
}: {
  item: ProgressItem
  userId: string
}) {
  const { data: movie, isLoading, error } = useMovieDetailLite(item.media_id)

  if (isLoading) {
    return (
      <div className="bg-cine-secondary/10 rounded-lg overflow-hidden border border-cine-secondary/20 h-96 flex items-center justify-center">
        <p className="text-cine-secondary/70">Cargando...</p>
      </div>
    )
  }

  if (error || !movie) {
    return (
      <div className="bg-cine-secondary/10 rounded-lg overflow-hidden border border-cine-secondary/20 h-96 flex items-center justify-center">
        <span className="text-cine-secondary/50 text-sm">{item.media_id}</span>
      </div>
    )
  }

  return (
    <HistoryCard
      id={item.id}
      mediaType={item.media_type}
      mediaId={item.media_id}
      title={movie.title}
      poster={movie.poster}
      position={item.position}
      duration={item.duration}
      isCompleted={item.is_completed}
      watchCount={item.watch_count}
    />
  )
}
