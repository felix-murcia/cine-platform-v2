"use client"

import { useState } from 'react'

export interface PosterImageProps {
  src: string
  alt: string
  placeholderSrc?: string
  priority?: boolean
  className?: string
}

/**
 * Póster con efecto blur-up: muestra un placeholder desenfocado y revela la
 * imagen real en cuanto termina de cargar.
 */
export function PosterImage({
  src,
  alt,
  placeholderSrc = '/images/default.avif',
  priority = false,
  className = '',
}: PosterImageProps) {
  const [loaded, setLoaded] = useState(false)

  return (
    <div data-testid="poster-frame" className="poster-frame">
      <img
        data-testid="poster-placeholder"
        className="poster-placeholder"
        src={placeholderSrc}
        alt=""
        aria-hidden="true"
      />
      <img
        data-testid="poster-image"
        className={`poster-image${loaded ? ' loaded' : ''} ${className}`}
        src={src}
        alt={alt}
        loading={priority ? 'eager' : 'lazy'}
        decoding="async"
        onLoad={() => setLoaded(true)}
        onError={() => setLoaded(true)}
      />
    </div>
  )
}