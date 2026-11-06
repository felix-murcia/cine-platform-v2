"use client"

import Link from 'next/link'
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'

interface Episode {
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
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando serie...</p>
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

  return (
    <div className="container mx-auto px-4 py-8">
      <Link
        href="/series"
        className="text-cine-accent hover:underline mb-6 inline-block"
      >
        ← Volver a series
      </Link>

      {/* ── Cabecera estilo movie-info: póster lateral + metadatos ── */}
      <section className="movie-info">
        <div className="info-header">
          {/* Poster */}
          {serie.poster ? (
            <img
              src={posterSrc(serie.poster)}
              alt={serie.name}
              className="max-h-[340px] w-auto object-cover rounded-xl shadow-xl border border-cine-secondary-10"
              loading="lazy"
            />
          ) : (
            <div className="max-h-[340px] w-full bg-cine-secondary-10 rounded-xl flex items-center justify-center border border-cine-secondary-10">
              <span className="text-cine-secondary-50 text-sm">
                {serie.name}
              </span>
            </div>
          )}

          {/* Metadatos */}
          <div className="movie-header">
            <h2>{serie.name}</h2>
            {yearDisplay && <span className="movie-year">({yearDisplay})</span>}

            <div className="movie-meta">
              {serie.imdb_rating && (
                <span className="meta-item rating">
                  ⭐ {serie.imdb_rating.toFixed(1)}
                </span>
              )}
              {serie.total_seasons && (
                <span className="meta-item">
                  {serie.total_seasons} temporada{serie.total_seasons !== 1 ? 's' : ''}
                </span>
              )}
            </div>

            {genres.length > 0 && (
              <div className="genres">
                {genres.map((g) => (
                  <span key={g} className="genre-tag">{g}</span>
                ))}
              </div>
            )}

            {serie.plot && <p className="plot">{serie.plot}</p>}
          </div>
        </div>

        {/* Reparto */}
        {cast.length > 0 && (
          <>
            <div className="info-divider" />
            <div className="cast-section">
              <h3 className="cast-title">Reparto</h3>
              <div className="cast-list">
                {cast.map((actor, i) => (
                  <span key={i} className="cast-item">{actor}</span>
                ))}
              </div>
            </div>
          </>
        )}
      </section>

      {/* ── Temporadas / episodios (rejilla aireada debajo) ── */}
      <div className="mt-10">
        {selectedSeason == null ? (
          // ── Vista de temporadas (clicables) ──
          <>
            <h2 className="text-2xl font-semibold text-cine-secondary mb-6">
              Temporadas
            </h2>
            <div
              className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-6"
            >
              {seasons.map((s) => {
                const eps = episodesBySeason.get(s) ?? []
                return (
                  <button
                    key={s}
                    onClick={() => setSelectedSeason(s)}
                    className="flex flex-col items-start justify-between p-6 rounded-xl bg-cine-secondary-5 border border-cine-secondary-10 hover:bg-cine-secondary-10 hover:border-cine-accent/40 transition min-h-[150px]"
                  >
                    <div>
                      <span className="text-3xl font-bold text-cine-secondary block">
                        Temporada {s}
                      </span>
                      <span className="text-xs text-cine-secondary-50 mt-1">
                        {`${eps.length} episodio${eps.length !== 1 ? 's' : ''}`}
                      </span>
                    </div>
                    <div className="text-cine-accent/30">
                      →
                    </div>
                  </button>
                )
              })}
            </div>
            {seasons.length === 0 && (
              <p className="text-cine-secondary-70">
                No hay temporadas disponibles para esta serie.
              </p>
            )}
          </>
        ) : (
          // ── Vista de episodios de la temporada seleccionada ──
          <>
            <div className="flex items-center gap-2 mb-6">
              <button
                onClick={(e) => {
                  e.preventDefault()
                  setSelectedSeason(null)
                }}
                className="text-cine-accent hover:underline text-sm font-medium flex items-center gap-1.5 transition"
              >
                <span>←</span> Todas las temporadas
              </button>
            </div>
            <h2 className="text-2xl font-semibold text-cine-secondary mb-6">
              Temporada {selectedSeason}
            </h2>
            {seasonEpisodes.length > 0 ? (
              <div
                className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-6"
              >
                {seasonEpisodes.map((ep) => (
                  <Link
                    key={ep.id}
                    href={`/series/${serieId}/episodes/${ep.id}`}
                    className="flex flex-col gap-3 p-6 rounded-xl bg-cine-secondary-5 border border-cine-secondary-10 hover:bg-cine-secondary-10 hover:border-cine-accent/40 transition min-h-[170px]"
                  >
                    <div className="text-cine-accent font-mono text-xs font-bold uppercase tracking-wider">
                      S{ep.season.toString().padStart(2, '0')}E{ep.episode_number
                      .toString()
                      .padStart(2, '0')}
                    </div>
                    <div className="text-sm font-semibold text-cine-secondary line-clamp-2 leading-snug">
                      {ep.title}
                    </div>
                    {ep.duration && (
                      <span className="text-xs text-cine-secondary-50 mt-auto">
                        {ep.duration} min
                      </span>
                    )}
                  </Link>
                ))}
              </div>
            ) : (
              <p className="text-cine-secondary-70">
                Sin episodios en esta temporada
              </p>
            )}
          </>
        )}
      </div>
    </div>
  )
}
