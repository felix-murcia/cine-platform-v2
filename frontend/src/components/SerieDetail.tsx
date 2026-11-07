"use client"

import Link from 'next/link'
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { SeasonsSelector } from '@/components/SeasonsSelector'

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

/** Obtiene el detalle de la serie con sus episodios (ya trae `season` por episodio). */
function useSerie(serieId: string) {
  return useQuery({
    queryKey: ['serie', serieId],
    queryFn: async () => {
      return apiClient.get<Serie>(`/catalog/series/${serieId}`)
    },
    enabled: !!serieId,
  })
}

/** Construye la URL del póster: data URL (AVIF embebido en BD) o default.avif. */
function posterSrc(poster?: string | null): string {
  if (!poster) return '/images/default.avif'
  if (poster.startsWith('data:') || poster.startsWith('/')) return poster
  return '/images/default.avif'
}

export function SerieDetail({ serieId }: SerieDetailProps) {
  const { data: serie, isLoading, error } = useSerie(serieId)
  const [selectedSeason, setSelectedSeason] = useState<number | null>(null)

  if (isLoading) {
    return (
      <div className="bg-[#0B0E14] text-white flex flex-col items-center justify-center py-20 min-h-screen">
        <p className="text-gray-400">Cargando serie...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-[#0B0E14] text-white flex flex-col items-center justify-center py-20 min-h-screen">
        <p className="text-red-500">Error cargando la serie</p>
      </div>
    )
  }

  if (!serie) {
    return (
      <div className="bg-[#0B0E14] text-white flex flex-col items-center justify-center py-20 min-h-screen">
        <p className="text-red-500">No se encontró la serie</p>
      </div>
    )
  }

  // Rango de años para mostrar: 2008, o 2008 – 2013
  const yearDisplay = serie.year_start
    ? `${serie.year_start}${
        serie.year_end && serie.year_end !== serie.year_start
          ? ` – ${serie.year_end}`
          : ''
      }`
    : null

  // Géneros (puede venir como "Drama, Crimen")
  const genres = serie.genre
    ? String(serie.genre).split(',').map((g) => g.trim()).filter(Boolean)
    : []

  // Reparto (viene como cadena separada por comas)
  const cast = serie.actors
    ? String(serie.actors).split(',').map((s) => s.trim()).filter(Boolean)
    : []

  // Agrupar episodios por temporada (ordenados por número de episodio)
  const episodesBySeason = new Map<number, Episode[]>()
  ;(serie.episodes || []).forEach((ep: Episode) => {
    const bucket = episodesBySeason.get(ep.season) ?? []
    bucket.push(ep)
    episodesBySeason.set(ep.season, bucket)
  })
  episodesBySeason.forEach((eps) =>
    eps.sort((a, b) => a.episode_number - b.episode_number)
  )
  const seasons = Array.from(episodesBySeason.keys()).sort((a, b) => a - b)

  const seasonEpisodes =
    selectedSeason != null ? (episodesBySeason.get(selectedSeason) ?? []) : []

  const trailerEmbedUrl = serie.trailer_url
    ? `https://www.youtube.com/embed/${serie.trailer_url}?autoplay=0`
    : null

  return (
    <div className="bg-[#0B0E14] text-white min-h-screen p-6">
      {/* 1. CABECERA (Póster + Info) */}
      <div className="flex flex-col md:flex-row gap-8 mb-12">
        {serie.poster ? (
          <img
            src={posterSrc(serie.poster)}
            alt={serie.name}
            className="w-64 h-96 object-cover rounded-lg shadow-lg"
            loading="lazy"
          />
        ) : (
          <div className="w-64 h-96 bg-[#151A24] rounded-lg flex items-center justify-center border border-gray-700">
            <span className="text-gray-500 text-sm">{serie.name}</span>
          </div>
        )}
        <div className="flex flex-col">
          <h1 className="text-4xl font-bold mb-2 leading-tight">
            {serie.name}
            {yearDisplay && (
              <span className="text-gray-400 text-2xl ml-2">({yearDisplay})</span>
            )}
          </h1>
          <div className="flex gap-4 text-[#00E5FF] font-semibold mb-4">
            {serie.imdb_rating && <span>⭐ {serie.imdb_rating.toFixed(1)}</span>}
            <span>•</span>
            <span>{serie.total_seasons} Temporadas</span>
            <span>•</span>
            {genres.length > 0 && <span>{genres.join(', ')}</span>}
          </div>
          <p className="text-gray-300 max-w-3xl">
            {serie.plot || 'Sin sinopsis disponible'}
          </p>
        </div>
      </div>

      {/* 2. REPARTO */}
      {cast.length > 0 && (
        <div className="mb-12">
          <h2 className="text-xl text-gray-400 font-bold tracking-widest mb-4">
            REPARTO
          </h2>
          <div className="flex flex-wrap gap-3">
            {cast.map((actor, i) => (
              <span
                key={i}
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
          <SeasonsSelector
            seasons={seasons}
            episodesBySeason={episodesBySeason}
            selectedSeason={selectedSeason}
            onSeasonSelect={setSelectedSeason}
          />

          {seasons.length === 0 && (
            <p className="text-gray-400">
              No hay temporadas disponibles para esta serie.
            </p>
          )}

          {/* Lista de episodios de la temporada seleccionada */}
          {selectedSeason != null && (
            <div className="flex flex-col gap-3">
              {seasonEpisodes.length > 0 ? (
                seasonEpisodes.map((ep) => (
                  <Link
                    key={ep.id}
                    href={`/series/${serieId}/episodes/${ep.id}`}
                    className="flex justify-between items-center p-4 bg-[#151A24] rounded-lg hover:bg-gray-800 cursor-pointer transition-colors"
                  >
                    <div>
                      <span className="text-[#00E5FF] font-bold mr-3">
                        {`S${ep.season.toString().padStart(2, '0')}E${ep.episode_number
                          .toString()
                          .padStart(2, '0')}`}
                      </span>{' '}
                      <span>{ep.title}</span>
                    </div>
                    {ep.duration && (
                      <span className="text-gray-500 text-sm">
                        {ep.duration} min
                      </span>
                    )}
                  </Link>
                ))
              ) : (
                <p className="text-gray-400">Sin episodios en esta temporada</p>
              )}
            </div>
          )}
        </div>

        {/* Columna Derecha: Tráiler de YouTube */}
        <div className="flex-1">
          {trailerEmbedUrl ? (
            <div className="aspect-video w-full rounded-lg overflow-hidden shadow-lg border border-[#00E5FF]/30">
              <iframe
                src={trailerEmbedUrl}
                className="w-full h-full"
                allowFullScreen
                title={`Tráiler de ${serie.name}`}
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
