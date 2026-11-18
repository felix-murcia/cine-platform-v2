import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { FavoriteCard } from '@/components/FavoriteCard'

interface FavoriteItem {
  id: string
  user_id: string
  media_type: string
  media_id: string
  created_at?: string | null
}

interface FavoriteDetail {
  id: string
  title: string
  poster?: string | null
}

interface FavoriteListProps {
  userId: string
}

export function useFavorites(userId: string) {
  return useQuery({
    queryKey: ['favorites', userId],
    queryFn: async () => {
      return apiClient.get<FavoriteItem[]>(`/watchlist/favorites/me`)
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
      return `/catalog/series/${mediaId}`
    default:
      return `/catalog/movies/${mediaId}`
  }
}

export function useMediaDetailLite(mediaType: string, mediaId: string) {
  return useQuery({
    queryKey: ['media-lite', mediaType, mediaId],
    queryFn: async () => {
      return apiClient.get<FavoriteDetail>(mediaDetailEndpoint(mediaType, mediaId))
    },
    enabled: !!mediaId,
  })
}

export function FavoriteList({ userId }: FavoriteListProps) {
  const { data: favorites, isLoading, error } = useFavorites(userId)

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando favoritos...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando favoritos</p>
      </div>
    )
  }

  if (!favorites || favorites.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <p className="text-cine-secondary-70 mb-4">No hay favoritos aún</p>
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
      <h1 className="text-3xl font-bold text-cine-secondary mb-8">Mis Favoritos</h1>
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-6">
        {favorites.map((fav) => (
          <div key={fav.id} className="flex flex-col h-full">
            <FavoriteMovieItem
              key={fav.media_id}
              fav={fav}
              userId={userId}
            />
          </div>
        ))}
      </div>
    </div>
  )
}

function FavoriteMovieItem({ fav, userId }: { fav: FavoriteItem; userId: string }) {
  const { data: movie, isLoading, error } = useMediaDetailLite(fav.media_type, fav.media_id)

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
        <p className="text-cine-secondary-50">{fav.media_id}</p>
      </div>
    )
  }

  return (
    <FavoriteCard
      id={fav.id}
      mediaType={fav.media_type}
      mediaId={fav.media_id}
      title={movie.title}
      poster={movie.poster}
      userId={userId}
      isFavorited={true}
    />
  )
}
