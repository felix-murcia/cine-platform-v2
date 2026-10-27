"use client"

import Link from 'next/link'
import { useSerie } from '@/app/series/[id]/page'

interface Episode {
  id: string
  title: string
  season: number
  episode_number: number
  duration?: number | null
}

interface SerieDetailProps {
  serieId: string
}

export function SerieDetail({ serieId }: SerieDetailProps) {
  const { data: serie, isLoading, error } = useSerie(serieId)

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary/70">Cargando serie...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando la serie</p>
      </div>
    )
  }

  if (!serie) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">No se encontró la serie</p>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex flex-col md:flex-row gap-8">
        <div className="md:w-1/3">
          {serie.poster ? (
            <img
              src={serie.poster}
              alt={serie.name}
              className="w-full rounded-lg shadow-lg"
            />
          ) : (
            <div className="w-full h-96 bg-cine-secondary/10 rounded-lg flex items-center justify-center">
              <span className="text-cine-secondary/50">{serie.name}</span>
            </div>
          )}
        </div>
        <div className="md:w-2/3 flex flex-col">
          <Link
            href="/series"
            className="text-cine-accent hover:underline mb-4 inline-block"
          >
            ← Volver a series
          </Link>
          <h1 className="text-3xl font-bold text-cine-secondary mb-2">
            {serie.name}
          </h1>
          <div className="flex gap-4 text-sm text-cine-secondary/70 mb-6">
            {serie.year_start && (
              <span>
                {serie.year_start}{serie.year_end ? ` – ${serie.year_end}` : ''}
              </span>
            )}
            {serie.genre && <span>· {serie.genre}</span>}
            {serie.total_seasons && <span>· {serie.total_seasons} temporadas</span>}
          </div>
          <p className="text-cine-secondary/70 mb-8">
            {serie.plot || 'Sin sinopsis disponible'}
          </p>

          <h2 className="text-xl font-semibold text-cine-secondary mb-4">
            Episodios
          </h2>
          {serie.episodes && serie.episodes.length > 0 ? (
            <div className="space-y-3">
              {serie.episodes.map((ep) => (
                <div
                  key={ep.id}
                  className="flex items-center gap-4 bg-cine-secondary/5 rounded-lg p-3 hover:bg-cine-secondary/10 transition"
                >
                  <span className="text-cine-secondary/50 text-xs font-mono">
                    S{ep.season}E{ep.episode_number}
                  </span>
                  <Link
                    href={`/series/${serieId}/episodes/${ep.id}`}
                    className="flex-1 text-cine-secondary hover:text-cine-accent"
                  >
                    {ep.title}
                  </Link>
                  {ep.duration && (
                    <span className="text-xs text-cine-secondary/50 ml-auto">
                      {ep.duration} min
                    </span>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-cine-secondary/70">Sin episodios disponibles</p>
          )}
        </div>
      </div>
    </div>
  )
}
