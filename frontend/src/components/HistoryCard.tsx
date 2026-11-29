import { moviePosterSrc } from '@/lib/poster'
import Link from 'next/link'

interface HistoryCardProps {
  id: string
  mediaType: string
  mediaId: string
  title: string
  poster?: string | null
  watchDate: string
}

/**
 * Formatea watch_date (ISO 8601 con zona, p. ej. 2026-10-30T12:00:00Z) en hora
 * local del usuario. El backend ya devuelve la fecha con zona (fix de backend
 * 89768c1), así que new Date(iso) se interpreta correctamente y no hay
 * desplazamiento. Formato: dd/mm/aaaa hh:mm (local).
 */
function formatWatchDate(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) {
    return iso
  }
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(d.getDate())}/${pad(d.getMonth() + 1)}/${d.getFullYear()} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function HistoryCard({
  id,
  mediaType,
  mediaId,
  title,
  poster,
  watchDate,
}: HistoryCardProps) {
  const posterSrc =
    mediaType === 'movie' ? moviePosterSrc(mediaId, poster) : poster

  return (
    <div className="bg-cine-secondary-10 rounded-lg overflow-hidden border border-cine-secondary-20 hover:border-cine-accent-50 transition group">
      <Link href={`/movies/${mediaId}`} className="block" title={title}>
        <div className="relative h-48 bg-cine-secondary-20 flex items-center justify-center">
          {posterSrc ? (
            <img
              src={posterSrc}
              alt={title}
              loading="lazy"
              className="w-full h-full object-cover group-hover:opacity-90 transition"
            />
          ) : (
            <span className="text-cine-secondary-50 text-sm">{title}</span>
          )}
        </div>
      </Link>
      <div className="p-3">
        <h3 className="font-semibold text-cine-secondary">{title}</h3>
        <p className="text-sm text-cine-secondary-70 mt-1">
          {formatWatchDate(watchDate)}
        </p>
        <Link
          href={`/movies/${mediaId}`}
          className="text-xs text-cine-accent mt-2 inline-block underline hover:text-cine-accent-80"
        >
          Ver detalle
        </Link>
      </div>
    </div>
  )
}
