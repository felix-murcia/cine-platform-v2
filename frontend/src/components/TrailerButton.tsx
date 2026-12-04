"use client"

import { useEffect, useState } from 'react'
import { Clapperboard, X } from 'lucide-react'
import { trailerEmbedUrl } from '@/lib/trailer'

interface TrailerButtonProps {
  url?: string | null
  title?: string
  /** Para detener el vídeo principal mientras se ve el tráiler. */
  onOpen?: () => void
}

/** Botón «Tráiler» de la barra del reproductor, con su ventana. */
export function TrailerButton({ url, title, onOpen }: TrailerButtonProps) {
  const [open, setOpen] = useState(false)
  const embedUrl = trailerEmbedUrl(url)
  const label = title ? `Tráiler de ${title}` : 'Tráiler'

  useEffect(() => {
    if (!open) return
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('keydown', closeOnEscape)
    return () => document.removeEventListener('keydown', closeOnEscape)
  }, [open])

  if (!embedUrl) return null

  return (
    <>
      <button
        type="button"
        className="play-ctrl-btn trailer-btn"
        onClick={() => {
          onOpen?.()
          setOpen(true)
        }}
      >
        <Clapperboard aria-hidden="true" />
        <span className="trailer-text">Tráiler</span>
      </button>
      {open && (
        <div className="cast-modal">
          <div
            className="cast-modal-content trailer-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="trailer-heading"
          >
            <div className="cast-modal-header">
              <div className="cast-modal-title">
                <h3 id="trailer-heading">{label}</h3>
              </div>
              <button
                type="button"
                className="cast-modal-close"
                aria-label="Cerrar"
                autoFocus
                onClick={() => setOpen(false)}
              >
                <X aria-hidden="true" />
              </button>
            </div>
            <iframe
              className="trailer-frame"
              src={embedUrl}
              title={label}
              allow="autoplay; encrypted-media; picture-in-picture"
              allowFullScreen
            />
            <p className="trailer-credit">
              Datos de TMDB. Este producto usa la API de TMDB, pero no está avalado ni
              certificado por TMDB.
            </p>
          </div>
        </div>
      )}
    </>
  )
}
