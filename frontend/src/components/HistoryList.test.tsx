import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { HistoryList } from '@/components/HistoryList'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)

const renderWithQueryClient = (component: React.ReactElement) => {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
})

describe('HistoryList', () => {
  it('renderiza lista de historial de reproduccion (poster, titulo, fecha, link a detalle)', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === '/watchlist/history/me') {
        return Promise.resolve([
          {
            id: 'h1',
            user_id: 'u1',
            media_type: 'movie',
            media_id: 'm1',
            watch_date: '2026-10-30T12:00:00Z',
            duration_watched: 3600,
          },
          {
            id: 'h2',
            user_id: 'u1',
            media_type: 'movie',
            media_id: 'm2',
            watch_date: '2026-10-29T08:30:00Z',
            duration_watched: 1800,
          },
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

    renderWithQueryClient(<HistoryList userId="u1" />)

    await waitFor(() => {
      expect(screen.getByText('Pelicula 1')).toBeInTheDocument()
      expect(screen.getByText('Pelicula 2')).toBeInTheDocument()
    })

    // Fecha formateada en hora local (una fecha por tarjeta).
    await waitFor(() => {
      expect(screen.getAllByText(/\d{2}\/\d{2}\/\d{4}/)).toHaveLength(2)
    })

    // Link a detalle de pelicula (uno por tarjeta).
    expect(screen.getAllByRole('link', { name: /ver detalle/i })).toHaveLength(2)

    expect(mockGet).toHaveBeenCalledWith('/watchlist/history/me')
  })

  it('muestra estado vacio con link al catalogo cuando no hay historial', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === '/watchlist/history/me') {
        return Promise.resolve([] as any)
      }
      return Promise.resolve(null)
    })

    renderWithQueryClient(<HistoryList userId="u1" />)

    await waitFor(() => {
      expect(screen.getByText(/no hay historial de reproduccion/i)).toBeInTheDocument()
    })

    const catalogoLink = screen.getByRole('link', { name: /ir al catalogo/i })
    expect(catalogoLink).toBeInTheDocument()
    expect(catalogoLink).toHaveAttribute('href', '/catalog')
  })
})
