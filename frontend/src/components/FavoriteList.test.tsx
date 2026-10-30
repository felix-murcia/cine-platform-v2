import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { FavoriteList } from '@/components/FavoriteList'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    delete: vi.fn(),
    post: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)
const mockDelete = vi.mocked(apiClient.delete)

const renderWithQueryClient = (component: React.ReactElement) => {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
})

describe('FavoriteList', () => {
  it('renderiza lista de películas favoritas', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === '/watchlist/favorites/me') {
        return Promise.resolve([
          { id: 'f1', user_id: 'u1', media_type: 'movie', media_id: 'm1', created_at: '2024-01-01T00:00:00Z' },
          { id: 'f2', user_id: 'u1', media_type: 'movie', media_id: 'm2', created_at: '2024-01-02T00:00:00Z' },
        ] as any)
      }
      if (url === '/catalog/movies/m1') {
        return Promise.resolve({ id: 'm1', title: 'Pelicula 1', poster: '/p1.jpg' } as any)
      }
      if (url === '/catalog/movies/m2') {
        return Promise.resolve({ id: 'm2', title: 'Pelicula 2', poster: '/p2.jpg' } as any)
      }
      return Promise.resolve(null)
    })

    renderWithQueryClient(<FavoriteList userId="u1" />)

    await waitFor(() => {
      expect(screen.getByText('Pelicula 1')).toBeInTheDocument()
      expect(screen.getByText('Pelicula 2')).toBeInTheDocument()
    })

    expect(mockGet).toHaveBeenCalledWith('/watchlist/favorites/me')
  })

  it('muestra estado vacío cuando no hay favoritos', async () => {
    mockGet.mockResolvedValue([] as any)

    renderWithQueryClient(<FavoriteList userId="u1" />)

    await waitFor(() => {
      expect(screen.getByText(/no hay favoritos/i)).toBeInTheDocument()
    })
  })

  it('elimina un favorito al hacer clic en quitar', async () => {
    mockGet.mockResolvedValue([
      { id: 'f1', user_id: 'u1', media_type: 'movie', media_id: 'm1', created_at: '2024-01-01T00:00:00Z' },
    ] as any)
    mockDelete.mockResolvedValue(undefined)

    renderWithQueryClient(<FavoriteList userId="u1" />)

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /quitar de favoritos/i })).toBeInTheDocument()
    })

    fireEvent.click(screen.getByRole('button', { name: /quitar de favoritos/i }))
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(mockDelete).toHaveBeenCalledWith(
      '/watchlist/favorites/me/movie/m1'
    )
  })
})
