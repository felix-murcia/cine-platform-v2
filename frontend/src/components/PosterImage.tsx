"use client"

import { useState, ReactNode } from 'react'

export interface PosterImageProps {
  src: string
  alt: string
  placeholderSrc?: string
  priority?: boolean
  className?: string
  /** Contenido que solo se renderiza cuando la imagen real ha cargado (badges, etc.). */
  overlay?: ReactNode
}

/**
 * Póster con efecto blur-up: muestra un placeholder desenfocado y revela la
 * imagen real en cuanto termina de cargar.
 * Acepta blob URLs, data URLs o URLs normales.
 * No impone aspect-ratio: lo controla el contenedor padre.
 */
export function PosterImage({
  src,
  alt,
  placeholderSrc = '/images/default.avif',
  priority = false,
  className = '',
  overlay,
}: PosterImageProps) {
  // El estado se asocia a la URL, sin efectos que lo reinicien: una imagen en
  // caché puede cargar antes que ellos y `onLoad` no se repite.
  const [loadedSrc, setLoadedSrc] = useState<string | null>(null)
  const [failedSrc, setFailedSrc] = useState<string | null>(null)
  const imgSrc = failedSrc === src ? placeholderSrc : src
  const loaded = loadedSrc === imgSrc

  return (
    <>
      <img
        data-testid="poster-placeholder"
        className={`poster-placeholder ${className}`}
        src={placeholderSrc}
        alt=""
        aria-hidden="true"
      />
      <img
        data-testid="poster-image"
        className={`poster-image${loaded ? ' loaded' : ''} ${className}`}
        src={imgSrc}
        alt={alt}
        loading={priority ? 'eager' : 'lazy'}
        decoding="async"
        onLoad={() => setLoadedSrc(imgSrc)}
        onError={() => setFailedSrc(src)}
      />
      {loaded && overlay && (
        <div className="poster-overlay absolute inset-0" aria-hidden="true">
          {overlay}
        </div>
      )}
    </>
  )
}