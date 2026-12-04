/** Convierte el tráiler guardado (enlace, URL incrustable o identificador) en el `src` de un iframe. */
export function trailerEmbedUrl(trailerUrl?: string | null): string | null {
  if (!trailerUrl) return null
  const id = trailerUrl.startsWith('http')
    ? new URL(trailerUrl).searchParams.get('v')
    : trailerUrl
  return id ? `${process.env.NEXT_PUBLIC_VIDEO_EMBED_URL}/${id}?rel=0` : trailerUrl
}
