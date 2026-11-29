import { describe, it, expect } from 'vitest'
import { moviePosterSrc } from './poster'

const ENDPOINT = '/api/v1/catalog/movies/m1/poster'

describe('moviePosterSrc: los pósters se obtienen de la BD', () => {
  it.each(['https://m.media-amazon.com/p.jpg', 'http://x/p.jpg', 'data:image/avif;base64,AA=='])(
    '%s se sirve desde el endpoint del catálogo',
    (poster) => expect(moviePosterSrc('m1', poster)).toBe(ENDPOINT)
  )

  it('conserva una imagen local de la aplicación', () => {
    expect(moviePosterSrc('m1', '/images/default.avif')).toBe('/images/default.avif')
  })

  it.each([null, undefined, ''])('sin póster (%s) devuelve null', (poster) => {
    expect(moviePosterSrc('m1', poster)).toBeNull()
  })
})
