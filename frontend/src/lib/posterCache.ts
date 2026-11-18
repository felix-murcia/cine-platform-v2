/**
 * Cache en memoria para pósters cargados (blob URLs).
 * Evita recargar la misma imagen cuando el usuario hace scroll rápido
 * y la tarjeta vuelve a entrar en viewport.
 *
 * Inspirado en el legacy: thumbnailMemoryCache (Map) + CacheManager (Cache API).
 * Aquí usamos solo memoria por simplicidad; el browser cachea HTTP responses.
 */
class PosterMemoryCache {
  private cache = new Map<string, string>()
  private pending = new Map<string, Promise<string>>()

  /** Obtiene blob URL cacheada o null si no existe. */
  get(key: string): string | null {
    return this.cache.get(key) ?? null
  }

  /** Verifica si hay una entrada en cache (incluye cargas pendientes). */
  has(key: string): boolean {
    return this.cache.has(key) || this.pending.has(key)
  }

  /**
   * Obtiene o crea una carga para la clave.
   * Si ya hay una carga en curso, devuelve esa promesa (deduplicación).
   */
  async getOrLoad(key: string, loader: () => Promise<string>): Promise<string> {
    // Ya en cache → devolver inmediatamente
    const cached = this.cache.get(key)
    if (cached) return cached

    // Carga en curso → esperar esa promesa
    const pending = this.pending.get(key)
    if (pending) return pending

    // Nueva carga
    const promise = loader().then(
      (blobUrl) => {
        this.cache.set(key, blobUrl)
        this.pending.delete(key)
        return blobUrl
      },
      (err) => {
        this.pending.delete(key)
        throw err
      }
    )

    this.pending.set(key, promise)
    return promise
  }

  /** Almacena directamente una blob URL (útil tras fetch manual). */
  set(key: string, blobUrl: string): void {
    this.cache.set(key, blobUrl)
    this.pending.delete(key)
  }

  /** Limpia todo el cache. */
  clear(): void {
    this.cache.clear()
    this.pending.clear()
  }

  /** Estadísticas para debugging. */
  stats(): { cached: number; pending: number } {
    return { cached: this.cache.size, pending: this.pending.size }
  }
}

// Instancia singleton
export const posterCache = new PosterMemoryCache()