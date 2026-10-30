import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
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

const renderWithQueryClient = (component: React.ReactElement) => {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
  mockPost.mockResolvedValue({ id: 'f1', user_id: 'u1', media_type: 'movie', media_id: 'm1' })
  mockDelete.mockResolvedValue(undefined)
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('FavoriteToggle', () => {
  it('renderiza botón "Agregar a favoritos" cuando no está favorito', () => {
    renderWithQueryClient(<FavoriteToggle userId="u1" mediaType="movie" mediaId="m1" isFavorited={false} />)
    expect(screen.getByRole('button', { name: /agregar a favoritos/i })).toBeInTheDocument()
  })

  it('renderiza botón "Quitar de favoritos" cuando está favorito', () => {
    renderWithQueryClient(<FavoriteToggle userId="u1" mediaType="movie" mediaId="m1" isFavorited={true} />)
    expect(screen.getByRole('button', { name: /quitar de favoritos/i })).toBeInTheDocument()
  })

  it('llama a POST /watchlist/favorites sin user_id al agregar favorito', async () => {
    renderWithQueryClient(<FavoriteToggle userId="u1" mediaType="movie" mediaId="m1" isFavorited={false} />)
    fireEvent.click(screen.getByRole('button', { name: /agregar a favoritos/i }))
    await new Promise((resolve) => setTimeout(resolve, 0))
    expect(mockPost).toHaveBeenCalledWith(
      '/watchlist/favorites',
      { media_type: 'movie', media_id: 'm1' }
    )
  })

  it('llama a DELETE /watchlist/favorites/me/{mediaType}/{mediaId} al quitar favorito', async () => {
    renderWithQueryClient(<FavoriteToggle userId="u1" mediaType="movie" mediaId="m1" isFavorited={true} />)
    fireEvent.click(screen.getByRole('button', { name: /quitar de favoritos/i }))
    await new Promise((resolve) => setTimeout(resolve, 0))
    expect(mockDelete).toHaveBeenCalledWith(
      '/watchlist/favorites/me/movie/m1'
    )
  })

  it('si la mutacion falla no cambia el estado del boton (no optimistic)', async () => {
    mockPost.mockRejectedValueOnce(new Error('403 CSRF'))

    renderWithQueryClient(<FavoriteToggle userId="u1" mediaType="movie" mediaId="m1" isFavorited={false} />)
    fireEvent.click(screen.getByRole('button', { name: /agregar a favoritos/i }))
    await new Promise((resolve) => setTimeout(resolve, 0))

    // El botón ya NO muestra "Agregar a favoritos" (no cambió a "Quitar")
    expect(screen.queryByRole('button', { name: /agregar a favoritos/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /quitar de favoritos/i })).not.toBeInTheDocument()
    // Y muestra el error
    expect(screen.getByRole('button', { name: /error al agregar/i })).toBeInTheDocument()
  })
})
