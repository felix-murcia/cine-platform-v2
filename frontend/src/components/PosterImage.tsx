"use client"

import { useState, useEffect, ReactNode } from 'react'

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
  const [loaded, setLoaded] = useState(false)
  const [imgSrc, setImgSrc] = useState(src)

  // Actualizar src si cambia la prop (ej. cache hit tardío)
  useEffect(() => {
    setImgSrc(src)
    setLoaded(false)
  }, [src])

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
        onLoad={() => setLoaded(true)}
        onError={() => {
          setImgSrc(placeholderSrc)
          setLoaded(true)
        }}
      />
      {loaded && overlay && (
        <div className="poster-overlay absolute inset-0" aria-hidden="true">
          {overlay}
        </div>
      )}
    </>
  )
}