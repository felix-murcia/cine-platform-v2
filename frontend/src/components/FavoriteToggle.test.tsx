import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { FavoriteToggle } from '@/components/FavoriteToggle'

vi.mock('@/lib/api', () => ({
  apiClient: {
    post: vi.fn(),
    delete: vi.fn(),
  },
}))

import { apiClient } from '@/lib/api'

const mockPost = vi.mocked(apiClient.post)
const mockDelete = vi.mocked(apiClient.delete)

beforeEach(() => {
  vi.clearAllMocks()
  mockPost.mockResolvedValue({ id: 'f1', user_id: 'u1', media_type: 'movie', media_id: 'm1' })
  mockDelete.mockResolvedValue(undefined)
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('FavoriteToggle', () => {
  it('renderiza botón "Agregar a favoritos" cuando no está favorito', () => {
    render(<FavoriteToggle userId="u1" mediaType="movie" mediaId="m1" isFavorited={false} />)
    expect(screen.getByRole('button', { name: /agregar a favoritos/i })).toBeInTheDocument()
  })

  it('renderiza botón "Quitar de favoritos" cuando está favorito', () => {
    render(<FavoriteToggle userId="u1" mediaType="movie" mediaId="m1" isFavorited={true} />)
    expect(screen.getByRole('button', { name: /quitar de favoritos/i })).toBeInTheDocument()
  })

  it('llama a POST al agregar favorito', async () => {
    render(<FavoriteToggle userId="u1" mediaType="movie" mediaId="m1" isFavorited={false} />)
    fireEvent.click(screen.getByRole('button', { name: /agregar a favoritos/i }))
    await new Promise((resolve) => setTimeout(resolve, 0))
    expect(mockPost).toHaveBeenCalledWith(
      '/watchlist/favorites',
      { user_id: 'u1', media_type: 'movie', media_id: 'm1' }
    )
  })

  it('llama a DELETE al quitar favorito', async () => {
    render(<FavoriteToggle userId="u1" mediaType="movie" mediaId="m1" isFavorited={true} />)
    fireEvent.click(screen.getByRole('button', { name: /quitar de favoritos/i }))
    await new Promise((resolve) => setTimeout(resolve, 0))
    expect(mockDelete).toHaveBeenCalledWith(
      '/watchlist/favorites/u1/movie/m1'
    )
  })
})
