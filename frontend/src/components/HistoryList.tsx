import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { HistoryCard } from '@/components/HistoryCard'

interface WatchHistoryItem {
  id: string
  user_id: string
  media_type: string
  media_id: string
  watch_date: string
  duration_watched: number
}

interface MediaDetailLite {
  id: string
  title: string
  poster?: string | null
}

/**
 * Historial de reproduccion del usuario (GET /watchlist/history/me).
 *
 * Nota: el endpoint no expone parametros de paginacion (limit/offset), por lo
 * que se devuelve la lista completa. La paginacion se deja como deuda B4b y no
 * requiere cambio de frontend mientras el endpoint no la soporte.
 */
export function useWatchHistory(userId: string) {
  return useQuery({
    queryKey: ['watch-history', userId],
    queryFn: async () => {
      return apiClient.get<WatchHistoryItem[]>(`/watchlist/history/me`)
    },
    enabled: !!userId,
  })
}

function mediaDetailEndpoint(mediaType: string, mediaId: string): string {
  switch (mediaType) {
    case 'movie':
      return `/catalog/movies/${mediaId}`
    case 'serie':
      return `/catalog/series/${mediaId}`
    case 'episode':
      // Episodes are part of a series; fetch the series and extract episode info
      return `/catalog/series/${mediaId}`
    default:
      return `/catalog/movies/${mediaId}`
  }
}

export function useMediaDetailLite(mediaType: string, mediaId: string) {
  return useQuery({
    queryKey: ['media-lite', mediaType, mediaId],
    queryFn: async () => {
      return apiClient.get<MediaDetailLite>(mediaDetailEndpoint(mediaType, mediaId))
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
        <p className="text-cine-secondary-70">Cargando historial...</p>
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
        <p className="text-cine-secondary-70 mb-4">
          No hay historial de reproduccion
        </p>
        <a
          href="/catalog"
          className="bg-cine-accent text-white px-6 py-3 rounded inline-block"
        >
          Ir al catalogo
        </a>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold text-cine-secondary mb-8">
        Historial de reproduccion
      </h1>
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-6">
        {history.map((item) => (
          <div key={item.id} className="flex flex-col h-full">
            <HistoryMovieItem item={item} />
          </div>
        ))}
      </div>
    </div>
  )
}

function HistoryMovieItem({
  item,
}: {
  item: WatchHistoryItem
}) {
  const { data: movie, isLoading, error } = useMediaDetailLite(item.media_type, item.media_id)

  if (isLoading) {
    return (
      <div className="bg-cine-secondary-10 rounded-lg overflow-hidden border border-cine-secondary-20 h-96 flex items-center justify-center">
        <p className="text-cine-secondary-70">Cargando...</p>
      </div>
    )
  }

  if (error || !movie) {
    return (
      <div className="bg-cine-secondary-10 rounded-lg overflow-hidden border border-cine-secondary-20 h-96 flex items-center justify-center">
        <span className="text-cine-secondary-50 text-sm">{item.media_id}</span>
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
      watchDate={item.watch_date}
    />
  )
}
