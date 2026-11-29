import { useMemo } from 'react'
import { moviePosterSrc } from '@/lib/poster'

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
 *   Cache-Control: public, no-cache
 *   ETag: "<id>-<versión de la película>"
 *
 * El navegador guarda la imagen y la revalida en cada uso: si no cambió,
 * recibe un 304 sin volver a descargarla.
 *
 * No se añaden parámetros ?t=timestamp a la URL porque eso rompería el caché.
 */
export function usePoster({ id, hasPoster, posterUrl, shouldLoad }: UsePosterOptions) {
  const posterSourceUrl = useMemo(() => {
    if (!hasPoster || !shouldLoad) return null
    return moviePosterSrc(id, posterUrl) ?? `/api/v1/catalog/movies/${id}/poster`
  }, [id, hasPoster, posterUrl, shouldLoad])

  return {
    blobUrl: posterSourceUrl,
    isLoading: false,
    error: null,
    reload: () => {},
  }
}
