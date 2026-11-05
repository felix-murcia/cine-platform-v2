import { useEffect, useState, useCallback } from 'react'
import { posterCache } from '@/lib/posterCache'
import { apiClient } from '@/lib/api'

interface UsePosterOptions {
  id: string
  hasPoster: boolean
  posterUrl?: string | null
  shouldLoad: boolean
}

/**
 * Hook para cargar pósters con cache en memoria (blob URLs).
 * Evita recargas al hacer scroll rápido.
 */
export function usePoster({ id, hasPoster, posterUrl, shouldLoad }: UsePosterOptions) {
  const [blobUrl, setBlobUrl] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<Error | null>(null)

  const cacheKey = `movie-poster-${id}`

  const loadPoster = useCallback(async () => {
    if (!hasPoster || !shouldLoad) return

    // Si ya tenemos blob URL en estado, no recargar
    if (blobUrl) return

    // Verificar cache
    const cached = posterCache.get(cacheKey)
    if (cached) {
      setBlobUrl(cached)
      return
    }

    // Evitar cargas duplicadas concurrentes
    if (posterCache.has(cacheKey)) {
      try {
        const url = await posterCache.getOrLoad(cacheKey, async () => {
          throw new Error('should not reach here')
        })
        setBlobUrl(url)
      } catch {
        // Si falla, intentar carga manual abajo
      }
      return
    }

    setIsLoading(true)
    setError(null)

    try {
      // 1. Obtener URL del póster del backend (data URL AVIF o URL externa)
      let posterSourceUrl: string
      if (posterUrl) {
        posterSourceUrl = posterUrl
      } else {
        const data = await apiClient.get<{ poster: string }>(`/catalog/movies/${id}/poster`)
        posterSourceUrl = data.poster
      }

      if (!posterSourceUrl) throw new Error('No poster URL')

      // 2. Si ya es data URL (AVIF embebido), usarla directamente
      if (posterSourceUrl.startsWith('data:')) {
        setBlobUrl(posterSourceUrl)
        posterCache.set(cacheKey, posterSourceUrl)
        return
      }

      // 3. Fetch como blob y crear object URL (persiste en memoria)
      const response = await fetch(posterSourceUrl)
      if (!response.ok) throw new Error(`HTTP ${response.status}`)

      const blob = await response.blob()
      const objectUrl = URL.createObjectURL(blob)

      setBlobUrl(objectUrl)
      posterCache.set(cacheKey, objectUrl)
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Failed to load poster'))
      setBlobUrl('/images/default.avif')
    } finally {
      setIsLoading(false)
    }
  }, [id, hasPoster, posterUrl, shouldLoad, blobUrl])

  // Efecto principal de carga
  useEffect(() => {
    loadPoster()
  }, [loadPoster])

  // Cleanup al desmontar (opcional: revocar object URLs si se quiere liberar memoria)
  // No revocamos para mantener el cache funcional durante la sesión

  return { blobUrl, isLoading, error, reload: loadPoster }
}