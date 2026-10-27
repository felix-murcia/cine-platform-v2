import Link from 'next/link'

export interface MovieCardProps {
  id: string
  title: string
  poster?: string | null
  year?: number | null
  genre?: string | null
}

export function MovieCard({ id, title, poster, year, genre }: MovieCardProps) {
  return (
    <Link href={`/movies/${id}`} className="block">
      <div className="bg-cine-secondary/10 rounded-lg overflow-hidden border border-cine-secondary/20 hover:border-cine-accent/50 transition group">
        {poster ? (
          <img
            src={poster}
            alt={title}
            className="w-full h-64 object-cover group-hover:opacity-90 transition"
          />
        ) : (
          <div className="w-full h-64 bg-cine-secondary/20 flex items-center justify-center">
            <span className="text-cine-secondary/50">{title}</span>
          </div>
        )}
        <div className="p-3">
          <h3 className="font-semibold text-cine-secondary">{title}</h3>
          <p className="text-sm text-cine-secondary/70 mt-1">
            {year || ''} {genre ? '· ' + genre : ''}
          </p>
        </div>
      </div>
    </Link>
  )
}
