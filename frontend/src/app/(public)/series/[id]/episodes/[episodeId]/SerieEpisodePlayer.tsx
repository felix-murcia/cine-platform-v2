"use client"

import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { VideoPlayer } from '@/components/VideoPlayer'

interface Serie {
  id: string
  name: string
  poster?: string | null
  trailer_url?: string | null
  episodes?: { id: string; season: number; episode_number: number; title?: string }[]
}

interface EpisodeStream {
  stream_url: string
  movie_id: string
  title: string
  poster?: string | null
  expires_at: string
}

/** «Temporada 4 · Episodio 7 · Título»; el título solo si no repite el de la serie. */
function episodeLabel(serie: Serie | undefined, episodeId: string): string {
  const episode = serie?.episodes?.find((item) => item.id === episodeId)
  if (!episode) return ''
  const title = episode.title === serie?.name ? '' : episode.title
  return [`Temporada ${episode.season}`, `Episodio ${episode.episode_number}`, title]
    .filter(Boolean)
    .join(' · ')
}

export function SerieEpisodePlayer({
  user,
  serieId,
  episodeId,
}: {
  user: { id: string; email: string; username: string; role: string }
  serieId: string
  episodeId: string
}) {
  const serieQuery = useQuery({
    queryKey: ['serie', serieId],
    queryFn: async () => {
      return apiClient.get<Serie>(`/catalog/series/${serieId}`)
    },
    enabled: !!serieId,
  })

  const streamQuery = useQuery({
    queryKey: ['stream', 'episode', episodeId],
    queryFn: async () => {
      return apiClient.get<EpisodeStream>(
        `/player/stream/episode/${episodeId}`
      )
    },
    enabled: !!episodeId,
  })

  if (serieQuery.isLoading || streamQuery.isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando episodio...</p>
      </div>
    )
  }

  if (serieQuery.error || streamQuery.error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando el episodio</p>
      </div>
    )
  }

  const serie = serieQuery.data
  const stream = streamQuery.data

  const header = (
    <header className="movie-header">
      <h1>{serie?.name}</h1>
      <p className="movie-meta meta-item">{episodeLabel(serie, episodeId)}</p>
    </header>
  )

  return (
    <div className="play-container">
      <Link
        href={`/series/${serieId}`}
        className="play-back"
      >
        ← Volver a {serie?.name || 'la serie'}
      </Link>

      {/* Video section */}
      <section className="video-section">
        {stream ? (
          <VideoPlayer
            streamUrl={stream.stream_url}
            poster={serie?.poster ?? null}
            mediaId={episodeId}
            mediaType="episode"
            title={serie?.name}
            trailerUrl={serie?.trailer_url}
          >
            {header}
          </VideoPlayer>
        ) : (
          <div className="aspect-video flex items-center justify-center rounded-lg bg-black text-cine-secondary-40">
            <Link
              href={`/login?redirect=${encodeURIComponent(`/series/${serieId}/episodes/${episodeId}`)}`}
              className="text-cine-accent hover:underline hover:text-amber-300 transition-colors cursor-pointer"
            >
              Inicia sesión para reproducir
            </Link>
          </div>
        )}
        {!stream && header}
      </section>
    </div>
  )
}

interface Serie {
  id: string
  name: string
  poster?: string | null
}

interface EpisodeStream {
  stream_url: string
  movie_id: string
  title: string
  poster?: string | null
  expires_at: string
}