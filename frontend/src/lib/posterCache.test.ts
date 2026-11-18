import { describe, it, expect, beforeEach } from 'vitest'
import { posterCache } from './posterCache'

describe('posterCache', () => {
  beforeEach(() => {
    posterCache.clear()
  })

  it('almacena y recupera blob URLs por clave', () => {
    const blobUrl = 'blob:http://localhost/abc-123'

    posterCache.set('movie-1', blobUrl)
    expect(posterCache.get('movie-1')).toBe(blobUrl)
    expect(posterCache.has('movie-1')).toBe(true)
  })

  it('devuelve null para claves inexistentes', () => {
    expect(posterCache.get('no-existe')).toBeNull()
    expect(posterCache.has('no-existe')).toBe(false)
  })

  it('limpia el cache', () => {
    posterCache.set('movie-1', 'blob:url')
    posterCache.clear()
    expect(posterCache.get('movie-1')).toBeNull()
  })

  it('getOrLoad deduplica cargas concurrentes', async () => {
    let loadCount = 0
    const loader = async () => {
      loadCount++
      return `blob:url-${loadCount}`
    }

    const [r1, r2, r3] = await Promise.all([
      posterCache.getOrLoad('movie-1', loader),
      posterCache.getOrLoad('movie-1', loader),
      posterCache.getOrLoad('movie-1', loader),
    ])

    expect(r1).toBe(r2)
    expect(r2).toBe(r3)
    expect(loadCount).toBe(1)
  })
})