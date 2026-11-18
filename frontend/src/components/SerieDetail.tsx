"use client"

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { apiClient } from '@/lib/api'
import styles from './SerieDetail.module.css'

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

/** IMDb devuelve un embedUrl completo; si llega solo el ID, se construye la URL de YouTube. */
function trailerSrc(trailerUrl?: string | null): string | null {
  if (!trailerUrl) return null
  if (trailerUrl.startsWith('http')) return trailerUrl
  return `https://www.youtube.com/embed/${trailerUrl}?rel=0`
}

export default function SerieDetail({ serieId }: SerieDetailProps) {
  const { data: serie, isLoading, error } = useSerie(serieId)
  const router = useRouter()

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

  const [selectedSeason, setSelectedSeason] = useState<Season | null>(null)

  if (isLoading) {
    return (
      <div className={styles.container}>
        <p>Cargando serie...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className={styles.container}>
        <p>Error cargando la serie</p>
      </div>
    )
  }

  if (!serie) {
    return (
      <div className={styles.container}>
        <p>No se encontró la serie</p>
      </div>
    )
  }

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

  const activeSeason = selectedSeason ?? seasons[0] ?? null
  const embedUrl = trailerSrc(serie.trailer_url)

  return (
    <div className={styles.container}>

      {/* CABECERA: Póster a la izquierda, Info + Tráiler a la derecha */}
      <div className={styles.headerSection}>

        {/* 1. Póster */}
        <div className={styles.posterContainer}>
          <img
            src={serie.poster || '/images/default.avif'}
            alt={serie.name}
            className={styles.posterImage}
          />
        </div>

        {/* 2. Info y Tráiler */}
        <div className={styles.infoAndTrailer}>
          <h1 className={styles.title}>{serie.name}</h1>

          <div className={styles.metadata}>
            <span>⭐ {serie.imdb_rating?.toFixed(1)}</span>
            <span className={styles.dot}>•</span>
            <span>{serie.total_seasons} Temporadas</span>
            <span className={styles.dot}>•</span>
            <span className={styles.genre}>{genres.join(', ')}</span>
          </div>

          {/* Tráiler */}
          <div className={styles.trailerContainer}>
            {embedUrl ? (
              <iframe
                src={embedUrl}
                className={styles.trailerIframe}
                allowFullScreen
                title="Trailer"
              />
            ) : (
              <div className={styles.noTrailer}>
                No hay tráiler disponible
              </div>
            )}
          </div>
        </div>
      </div>

      {/* SECCIÓN CENTRAL: Sinopsis y Reparto (Ocupan todo el ancho) */}
      <div className={styles.detailsSection}>
        <p className={styles.plot}>{serie.plot}</p>

        <div className={styles.castSection}>
          <h3 className={styles.castTitle}>REPARTO</h3>
          <div className={styles.castList}>
            {cast.map((actor, idx) => (
              <span key={idx} className={styles.castPill}>{actor}</span>
            ))}
          </div>
        </div>
      </div>

      {/* SECCIÓN TEMPORADAS */}
      <div className={styles.seasonsSection}>
        <h2 className={styles.sectionTitle}>Temporadas</h2>

        <div className={styles.tabsContainer}>
          {seasons.map(season => (
            <button
              key={season.number}
              onClick={() => setSelectedSeason(season)}
              className={`${styles.seasonTab} ${activeSeason?.number === season.number ? styles.activeTab : ''}`}
            >
              <div className={styles.seasonNumber}>Temporada {season.number}</div>
              <div className={styles.seasonCount}>{season.episodes.length} episodios</div>
            </button>
          ))}
        </div>

        <div className={styles.episodesList}>
          {activeSeason?.episodes.map(ep => (
            <div
              key={ep.id}
              className={styles.episodeItem}
              onClick={() => router.push(`/series/${serieId}/episodes/${ep.id}`)}
            >
              <div className={styles.episodeInfo}>
                <span className={styles.episodeNumber}>{ep.episode_number}</span>
                <span className={styles.episodeTitle}>{ep.title}</span>
              </div>
              <span className={styles.episodeDuration}>{ep.duration} min</span>
            </div>
          ))}
        </div>
      </div>

    </div>
  )
}
