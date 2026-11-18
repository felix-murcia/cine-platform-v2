import { useMemo } from 'react'

interface UsePosterOptions {
  id: string
  hasPoster: boolean
  posterUrl?: string | null
  shouldLoad: boolean
}

/**
 * Hook para cargar pósters aprovechando el caché HTTP del backend.
 *
 * El `src` apunta directamente al endpoint
 * GET /api/v1/catalog/movies/:id/poster, que ahora devuelve la imagen
 * binaria (AVIF) con:
 *   Cache-Control: public, max-age=31536000, immutable
 *   ETag: "<sha256 de la imagen>"
 *
 * Así el navegador cachea la imagen en disco y, al recargar la página, no
 * la vuelve a descargar (304 Not Modified o from disk cache).
 *
 * No se añaden parámetros ?t=timestamp a la URL porque eso rompería el caché.
 */
export function usePoster({ id, hasPoster, posterUrl, shouldLoad }: UsePosterOptions) {
  // URL del póster:
  // - Si ya viene del listado (data URL o URL directa), usarla tal cual.
  // - Si no, apuntar al endpoint del backend que sirve la imagen con caché HTTP.
  const posterSourceUrl = useMemo(() => {
    if (!hasPoster || !shouldLoad) return null
    if (posterUrl) return posterUrl
    return `/api/v1/catalog/movies/${id}/poster`
  }, [id, hasPoster, posterUrl, shouldLoad])

  return {
    blobUrl: posterSourceUrl,
    isLoading: false,
    error: null,
    reload: () => {},
  }
}
