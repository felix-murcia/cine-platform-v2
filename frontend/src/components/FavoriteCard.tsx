import Link from 'next/link'
import { moviePosterSrc } from '@/lib/poster'
import { FavoriteToggle } from '@/components/FavoriteToggle'

interface FavoriteCardProps {
  id: string
  mediaType: string
  mediaId: string
  title: string
  poster?: string | null
  userId: string
  isFavorited: boolean
}

export function FavoriteCard({
  id,
  mediaType,
  mediaId,
  title,
  poster,
  userId,
  isFavorited,
}: FavoriteCardProps) {
  const posterSrc =
    mediaType === 'movie' ? moviePosterSrc(mediaId, poster) : poster

  return (
    <div className="bg-cine-secondary-10 rounded-lg overflow-hidden border border-cine-secondary-20 flex flex-col h-full">
      <Link href={`/movies/${mediaId}`} className="block">
        {posterSrc ? (
          <img
            src={posterSrc}
            alt={title}
            loading="lazy"
            className="w-full h-64 object-cover group-hover:opacity-90 transition"
          />
        ) : (
          <div className="w-full h-64 bg-cine-secondary-20 flex items-center justify-center">
            <span className="text-cine-secondary-50">{title}</span>
          </div>
        )}
      </Link>
      <div className="p-3">
        <h3 className="font-semibold text-cine-secondary">{title}</h3>
        <FavoriteToggle
          userId={userId}
          mediaType={mediaType}
          mediaId={mediaId}
          isFavorited={isFavorited}
        />
      </div>
    </div>
  )
}
