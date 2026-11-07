"use client"

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'

export interface Episode {
  id: string
  title: string
  season: number
  episode_number: number
  duration?: number | null
}

interface Serie {
  id: string
  name: string
  poster?: string | null
  year_start?: number | null
  year_end?: number | null
  genre?: string | null
  plot?: string | null
  creator?: string | null
  actors?: string | null
  imdb_rating?: number | null
  total_seasons?: number | null
  trailer_url?: string | null
  episodes?: Episode[]
}

interface Season {
  number: number
  episodes: Episode[]
}

interface SerieDetailProps {
  serieId: string
}

function useSerie(serieId: string) {
  return useQuery({
    queryKey: ['serie', serieId],
    queryFn: async () => {
      return apiClient.get<Serie>(`/catalog/series/${serieId}`)
    },
    enabled: !!serieId,
  })
}

function posterSrc(poster?: string | null): string {
  if (!poster) return '/images/default.avif'
  if (poster.startsWith('data:') || poster.startsWith('/')) return poster
  return '/images/default.avif'
}

/** IMDb devuelve un embedUrl completo; si llega solo el ID, se construye la URL de YouTube. */
function trailerSrc(trailerUrl?: string | null): string | null {
  if (!trailerUrl) return null
  if (trailerUrl.startsWith('http')) {
    return trailerUrl.includes('?') ? `${trailerUrl}&autoplay=0` : `${trailerUrl}?autoplay=0`
  }
  return `https://www.youtube.com/embed/${trailerUrl}?autoplay=0`
}

export default function SerieDetail({ serieId }: SerieDetailProps) {
  const { data: serie, isLoading, error } = useSerie(serieId)

  const grouped = (serie?.episodes ?? []).reduce<Map<number, Episode[]>>(
    (map, ep) => {
      const bucket = map.get(ep.season) ?? []
      bucket.push(ep)
      map.set(ep.season, bucket)
      return map
    },
    new Map()
  )
  const seasons: Season[] = Array.from(grouped.entries())
    .map(([number, episodes]) => ({
      number,
      episodes: episodes.slice().sort((a, b) => a.episode_number - b.episode_number),
    }))
    .sort((a, b) => a.number - b.number)

  const [selectedSeason, setSelectedSeason] = useState<Season | null>(seasons[0] ?? null)

  if (isLoading) {
    return (
      <div className="bg-[#0B0E14] text-white min-h-screen p-6">
        <p className="text-gray-400">Cargando serie...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-[#0B0E14] text-white min-h-screen p-6">
        <p className="text-red-500">Error cargando la serie</p>
      </div>
    )
  }

  if (!serie) {
    return (
      <div className="bg-[#0B0E14] text-white min-h-screen p-6">
        <p className="text-red-500">No se encontró la serie</p>
      </div>
    )
  }

  const yearDisplay = serie.year_start
    ? `${serie.year_start}${
        serie.year_end && serie.year_end !== serie.year_start ? ` – ${serie.year_end}` : ''
      }`
    : null

  const genres = serie.genre
    ? String(serie.genre)
        .split(',')
        .map((g) => g.trim())
        .filter(Boolean)
    : []

  const cast = serie.actors
    ? String(serie.actors)
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
    : []

  const embedUrl = trailerSrc(serie.trailer_url)

  return (
    <div className="bg-[#0B0E14] text-white min-h-screen p-6">

      {/* 1. CABECERA (Póster + Info) */}
      <div className="flex flex-col md:flex-row gap-8 mb-12">
        <img
          src={posterSrc(serie.poster)}
          alt={serie.name}
          className="w-64 h-96 object-cover rounded-lg shadow-lg"
        />
        <div>
          <h1 className="text-4xl font-bold mb-2">
            {serie.name}{' '}
            <span className="text-gray-400 text-2xl font-normal">({yearDisplay})</span>
          </h1>
          <div className="flex flex-wrap gap-4 text-[#00E5FF] font-semibold mb-4">
            <span>⭐ {serie.imdb_rating?.toFixed(1)}</span>
            <span>•</span>
            <span>{serie.total_seasons} Temporadas</span>
            <span>•</span>
            <span>{genres.join(', ')}</span>
          </div>
          <p className="text-gray-300 max-w-3xl">{serie.plot || 'Sin sinopsis disponible'}</p>
        </div>
      </div>

      {/* 2. REPARTO */}
      {cast.length > 0 && (
        <div className="mb-12">
          <h2 className="text-xl text-gray-400 font-bold tracking-widest mb-4">REPARTO</h2>
          <div className="flex flex-wrap gap-3">
            {cast.map((actor, idx) => (
              <span
                key={idx}
                className="bg-[#151A24] px-3 py-1 rounded-full text-sm border border-gray-700"
              >
                {actor}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* 3. SECCIÓN TEMPORADAS + TRÁILER (Layout de 2 columnas) */}
      <div className="flex flex-col lg:flex-row gap-12">

        {/* Columna Izquierda: Temporadas y Episodios */}
        <div className="flex-1">
          <h2 className="text-2xl font-bold mb-6">Temporadas</h2>

          {/* Selector horizontal de temporadas */}
          <div className="flex flex-row gap-4 mb-6 overflow-x-auto pb-2">
            {seasons.map((season) => (
              <button
                key={season.number}
                onClick={() => setSelectedSeason(season)}
                className={`px-6 py-3 rounded-lg border transition-all ${
                  selectedSeason?.number === season.number
                    ? 'bg-[#00E5FF] text-[#0B0E14] border-[#00E5FF] font-bold'
                    : 'bg-[#151A24] text-white border-gray-700 hover:border-[#00E5FF]'
                }`}
              >
                <div className="text-lg">Temporada {season.number}</div>
                <div className="text-xs opacity-80">{season.episodes.length} episodios</div>
              </button>
            ))}
          </div>

          {/* Lista de episodios de la temporada seleccionada */}
          {selectedSeason && (
            <div className="flex flex-col gap-3">
              {selectedSeason.episodes.map((ep) => (
                <div
                  key={ep.id}
                  className="flex justify-between items-center p-4 bg-[#151A24] rounded-lg hover:bg-gray-800 cursor-pointer"
                >
                  <div>
                    <span className="text-[#00E5FF] font-bold mr-3">{ep.episode_number}</span>
                    <span>{ep.title}</span>
                  </div>
                  <span className="text-gray-500 text-sm">{ep.duration} min</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Columna Derecha: Tráiler de YouTube */}
        <div className="flex-1">
          <h2 className="text-2xl font-bold mb-6">Tráiler</h2>
          {embedUrl ? (
            <div className="aspect-video w-full rounded-lg overflow-hidden shadow-lg border border-[#00E5FF]/30">
              <iframe
                src={embedUrl}
                className="w-full h-full"
                allowFullScreen
                title="Trailer"
              />
            </div>
          ) : (
            <div className="aspect-video w-full bg-[#151A24] rounded-lg flex items-center justify-center text-gray-500 border border-gray-700">
              No hay tráiler disponible
            </div>
          )}
        </div>

      </div>
    </div>
  )
}
