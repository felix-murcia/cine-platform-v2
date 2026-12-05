import { Play } from 'lucide-react'
import { trailerEmbedUrl } from '@/lib/trailer'

export const TMDB_CREDIT =
  'Datos de TMDB. Este producto usa la API de TMDB, pero no está avalado ni certificado por TMDB.'

interface TrailerStageProps {
  trailerUrl?: string | null
  poster: string
  title?: string
  /** Mientras suena la película el tráiler se desmonta. */
  playing?: boolean
  /** Sin él no hay botón: la ficha de serie reproduce desde sus episodios. */
  onPlay?: () => void
}

/** Hueco principal de la ficha: tráiler (o póster) y, si procede, botón de reproducción. */
export function TrailerStage({ trailerUrl, poster, title, playing = false, onPlay }: TrailerStageProps) {
  const embedUrl = trailerEmbedUrl(trailerUrl)
  return (
    <div className="trailer-stage">
      {embedUrl && !playing ? (
        <>
          <iframe
            className="trailer-frame"
            src={embedUrl}
            title={`Tráiler de ${title}`}
            allow="encrypted-media; picture-in-picture"
            allowFullScreen
          />
          <p className="trailer-credit">{TMDB_CREDIT}</p>
        </>
      ) : (
        <img className="trailer-frame trailer-poster" src={poster} alt={title} />
      )}
      {onPlay && (
        <button type="button" className="cinema-play-btn" onClick={onPlay}>
          <Play aria-hidden="true" />
          Reproducir película
        </button>
      )}
    </div>
  )
}
