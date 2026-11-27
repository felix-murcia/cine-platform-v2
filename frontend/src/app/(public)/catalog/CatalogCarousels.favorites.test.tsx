import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Suspense } from 'react'
import { GenreCarousels } from './CatalogCarousels'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
  },
}))

vi.mock('@/stores/authStore', () => ({
  useAuthStore: () => ({
    user: { id: 'u1', email: 'ana@cine.test', username: 'ana', role: 'user' },
    isLoading: false,
  }),
}))

const mockGet = vi.mocked(apiClient.get)

const MOVIES = [
  { id: 'm0', title: 'Pelicula 0', genre: 'terror', year: 2000, has_poster: false },
  { id: 'm1', title: 'Pelicula 1', genre: 'terror', year: 2001, has_poster: false },
  { id: 'm2', title: 'Pelicula 2', genre: 'terror', year: 2002, has_poster: false },
]

function renderWithSuspense(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <Suspense fallback={<div>cargando...</div>}>{ui}</Suspense>
    </QueryClientProvider>,
  )
}

describe('Favoritos en el catálogo', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGet.mockImplementation(async (url: string) => {
      if (url === '/catalog/movies/by-genre') {
        return { terror: MOVIES }
      }
      if (url === '/watchlist/favorites/me') {
        return [
          {
            id: 'f1',
            user_id: 'u1',
            media_type: 'movie',
            media_id: 'm1',
            created_at: null,
          },
        ]
      }
      throw new Error(`Petición inesperada: ${url}`)
    })
  })

  it('hace una sola petición de favoritos para las 3 películas', async () => {
    renderWithSuspense(<GenreCarousels />)

    await screen.findByText('Pelicula 0')
    expect(screen.getAllByTestId('media-card')).toHaveLength(3)

    // La petición sale de un efecto: puede no haberse lanzado aún al pintar.
    const listCalls = () =>
      mockGet.mock.calls.filter(([url]) => url === '/watchlist/favorites/me')
    await waitFor(() => expect(listCalls()).toHaveLength(1))

    const perCardCalls = mockGet.mock.calls.filter(([url]) =>
      String(url).startsWith('/watchlist/favorites/me/movie/'),
    )

    expect(perCardCalls).toHaveLength(0)
  })
})
