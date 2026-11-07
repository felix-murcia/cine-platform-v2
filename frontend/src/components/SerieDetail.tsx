"use client"

import Link from 'next/link'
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

export default function SerieDetail({ serieId }: SerieDetailProps) {
  const { data: serie, isLoading, error } = useSerie(serieId)

  const defaultSeason = (serie?.episodes ?? [])
    .reduce<Map<number, Episode[]>>((map, ep) => {
      const bucket = map.get(ep.season) ?? []
      bucket.push(ep)
      map.set(ep.season, bucket)
      return map
    }, new Map())
  const seasons = Array.from(defaultSeason.entries())
    .map(([number, episodes]) => ({ number, episodes: episodes.slice().sort((a, b) => a.episode_number - b.episode_number) }))
    .sort((a, b) => a.number - b.number)
  const [selectedSeason, setSelectedSeason] = useState<{ number: number; episodes: Episode[] } | null>(
    seasons[0] ?? null
  )

  if (isLoading) {
    return (
      <div className="bg-[#0B0E14] text-white min-h-screen p-6 md:p-12">
        <p className="text-gray-400">Cargando serie...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-[#0B0E14] text-white min-h-screen p-6 md:p-12">
        <p className="text-red-500">Error cargando la serie</p>
      </div>
    )
  }

  if (!serie) {
    return (
      <div className="bg-[#0B0E14] text-white min-h-screen p-6 md:p-12">
        <p className="text-red-500">No se encontró la serie</p>
      </div>
    )
  }

  // Rango de años: 2008, o 2008 – 2013
  const yearDisplay = serie.year_start
    ? `${serie.year_start}${
        serie.year_end && serie.year_end !== serie.year_start
          ? ` – ${serie.year_end}`
          : ''
      }`
    : null

  // Géneros: "Drama, Crimen"
  const genres = serie.genre
    ? String(serie.genre).split(',').map((g) => g.trim()).filter(Boolean)
    : []

  // Reparto: cadena separada por comas
  const cast = serie.actors
    ? String(serie.actors).split(',').map((s) => s.trim()).filter(Boolean)
    : []

  const trailerEmbedUrl = serie.trailer_url
    ? `https://www.youtube.com/embed/${serie.trailer_url}?rel=0`
    : null

  return (
    <div className="bg-[#0B0E14] text-white min-h-screen p-6 md:p-12">
      
      {/* 1. CABECERA: Póster a la izquierda, info a la derecha */}
      <div className="flex flex-col md:flex-row gap-8 mb-12">
        <div className="w-full md:w-1/3 flex-shrink-0">
          <img 
            src={posterSrc(serie.poster)} 
            alt={serie.name} 
            className="w-full h-auto rounded-lg shadow-2xl border border-gray-800"
          />
        </div>
        
        <div className="w-full md:w-2/3 flex flex-col justify-center">
          <h1 className="text-4xl md:text-5xl font-bold mb-4">
            {serie.name} <span className="text-gray-400 text-2xl font-normal">({yearDisplay})</span>
          </h1>
          
          <div className="flex items-center gap-4 text-[#00E5FF] font-semibold mb-6">
            <span>⭐ {serie.imdb_rating?.toFixed(1)}</span>
            <span className="text-gray-600">•</span>
            <span>{serie.total_seasons} Temporadas</span>
            <span className="text-gray-600">•</span>
            <span>{genres.join(', ')}</span>
          </div>
          
          <p className="text-gray-300 text-lg leading-relaxed mb-8">
            {serie.plot || 'Sin sinopsis disponible'}
          </p>

          {/* REPARTO dentro de la columna de texto de la cabecera */}
          {cast.length > 0 && (
            <div>
              <h3 className="text-sm text-gray-500 font-bold tracking-widest mb-3 uppercase">Reparto</h3>
              <div className="flex flex-wrap gap-2">
                {cast.map((actor, idx) => (
                  <span key={idx} className="bg-[#151A24] px-3 py-1 rounded-full text-sm border border-gray-700">
                    {actor}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* 2. SECCIÓN INFERIOR: Temporadas a la izquierda, Tráiler a la derecha */}
      <div className="flex flex-col lg:flex-row gap-12 border-t border-gray-800 pt-10">
        
        {/* Columna Izquierda: Temporadas y Episodios */}
        <div className="flex-1">
          <h2 className="text-2xl font-bold mb-6">Temporadas</h2>
          
          {/* Selector horizontal de pestañas */}
          <div className="flex flex-row gap-4 mb-8 overflow-x-auto pb-2">
            {seasons.map((season) => (
              <button 
                key={`season-${season.number}`}
                onClick={() => setSelectedSeason(season)}
                className={`px-6 py-3 rounded-lg border transition-all duration-200 flex-shrink-0 ${
                  selectedSeason?.number === season.number 
                  ? 'bg-[#00E5FF] text-[#0B0E14] border-[#00E5FF] font-bold shadow-lg shadow-[#00E5FF]/20' 
                  : 'bg-[#151A24] text-white border-gray-700 hover:border-[#00E5FF]'
                }`}
              >
                <div className="text-lg">Temporada {season.number}</div>
                <div className={`text-xs ${selectedSeason?.number === season.number ? 'text-[#0B0E14]/70' : 'opacity-60'}`}>
                  {season.episodes.length} episodios
                </div>
              </button>
            ))}
          </div>

          {/* Lista de episodios */}
          {selectedSeason && (
            <div className="flex flex-col gap-3">
              {selectedSeason.episodes.map((ep) => (
                <div key={ep.id} className="flex justify-between items-center p-4 bg-[#151A24] rounded-lg border border-transparent hover:border-gray-600 transition-colors cursor-pointer">
                  <div className="flex items-center gap-4">
                    <span className="text-[#00E5FF] font-bold text-lg">{ep.episode_number}</span>
                    <span className="font-medium text-gray-200">{ep.title}</span>
                  </div>
                  <span className="text-gray-500 text-sm">{ep.duration} min</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Columna Derecha: Tráiler */}
        <div className="flex-1">
          <h2 className="text-2xl font-bold mb-6">Tráiler</h2>
          <div className="aspect-video w-full rounded-lg overflow-hidden border border-gray-700 bg-[#151A24] shadow-xl">
            {serie.trailer_url ? (
              <iframe 
                src={`https://www.youtube.com/embed/${serie.trailer_url}?rel=0`}
                className="w-full h-full"
                allowFullScreen
                title="Trailer"
              />
            ) : (
              <div className="w-full h-full flex items-center justify-center text-gray-500">
                No hay tráiler disponible
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  )
}
