/**
 * Los pósters de película se obtienen siempre de la BD (hallazgo 97): cualquier
 * póster que no sea una imagen local se pide al endpoint del catálogo.
 */
export function moviePosterSrc(movieId: string, poster?: string | null): string | null {
  if (!poster) return null
  if (poster.startsWith('/')) return poster
  return `/api/v1/catalog/movies/${movieId}/poster`
}
