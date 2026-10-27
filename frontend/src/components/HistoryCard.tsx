import Link from 'next/link'

interface HistoryCardProps {
  id: string
  mediaType: string
  mediaId: string
  title: string
  poster?: string | null
  position: number
  duration: number
  isCompleted: boolean
  watchCount: number
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${String(s).padStart(2, '0')}`
}

export function HistoryCard({
  id,
  mediaType,
  mediaId,
  title,
  poster,
  position,
  duration,
  isCompleted,
  watchCount,
}: HistoryCardProps) {
  const canResume = position > 0 && !isCompleted
  const progressPct = duration > 0 ? (position / duration) * 100 : 0

  return (
    <div className="bg-cine-secondary/10 rounded-lg overflow-hidden border border-cine-secondary/20 hover:border-cine-accent/50 transition group">
      <Link href={`/movies/${mediaId}`} className="block">
        <div className="relative h-48 bg-cine-secondary/20 flex items-center justify-center">
          {poster ? (
            <img
              src={poster}
              alt={title}
              className="w-full h-full object-cover group-hover:opacity-90 transition"
            />
          ) : (
            <span className="text-cine-secondary/50 text-sm">{title}</span>
          )}
          {canResume && (
            <div className="absolute top-2 right-2 bg-cine-accent text-white text-xs px-2 py-1 rounded">
              Reanudar
            </div>
          )}
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-cine-secondary/30">
            <div
              className="h-full bg-cine-accent"
              style={{ width: `${Math.min(progressPct, 100)}%` }}
            />
          </div>
        </div>
      </Link>
      <div className="p-3">
        <h3 className="font-semibold text-cine-secondary">{title}</h3>
        <p className="text-sm text-cine-secondary/70 mt-1">
          {formatTime(position)} / {formatTime(duration)}
        </p>
        {isCompleted && (
          <p className="text-xs text-green-400 mt-1">Completada</p>
        )}
        {canResume && (
          <p className="text-xs text-cine-accent mt-1">
            ✓ Puedes continuar viendo
          </p>
        )}
        <p className="text-xs text-cine-secondary/50 mt-2">
          {watchCount} reproducción{watchCount !== 1 ? 'es' : ''}
        </p>
      </div>
    </div>
  )
}
