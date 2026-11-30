import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import { apiClient } from '@/lib/api'
import { MovieGrid } from './MovieGrid'
import { SeriesGrid } from './SeriesGrid'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
}))

vi.mock('@/stores/authStore', () => ({
  useAuthStore: () => ({ user: { id: 'u1' }, isLoading: false }),
}))

const ITEMS = [
  { id: 'a', title: 'Uno', name: 'Uno' },
  { id: 'b', title: 'Dos', name: 'Dos' },
]

function mockApi(mediaType: 'movie' | 'serie') {
  vi.mocked(apiClient.get).mockImplementation(async (path: string) =>
    path === '/watchlist/favorites/me'
      ? [{ id: 'f', user_id: 'u1', media_type: mediaType, media_id: 'a' }]
      : { items: ITEMS, total: 2, limit: 20, offset: 0 },
  )
}

function renderGrid(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>)
}

const favoritePaths = () =>
  vi
    .mocked(apiClient.get)
    .mock.calls.map(([path]) => path)
    .filter((path) => path.startsWith('/watchlist'))

describe.each([
  ['películas', 'movie', <MovieGrid key="m" />],
  ['series', 'serie', <SeriesGrid key="s" />],
] as const)('favoritos en la rejilla de %s', (_name, mediaType, grid) => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockApi(mediaType)
  })

  it('pide los favoritos una sola vez y marca la tarjeta que toca', async () => {
    renderGrid(grid)

    await waitFor(() =>
      expect(screen.getAllByRole('button', { name: 'Quitar de favoritos' })).toHaveLength(1),
    )
    expect(favoritePaths()).toEqual(['/watchlist/favorites/me'])
  })

  it('al volver a la pantalla no repite las peticiones recientes', async () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const ui = <QueryClientProvider client={client}>{grid}</QueryClientProvider>
    const first = render(ui)
    await screen.findByRole('button', { name: 'Quitar de favoritos' })
    const calls = vi.mocked(apiClient.get).mock.calls.length
    first.unmount()

    render(ui)
    await screen.findByRole('button', { name: 'Quitar de favoritos' })

    expect(apiClient.get).toHaveBeenCalledTimes(calls)
  })

  it('guarda el favorito con su tipo de medio', async () => {
    renderGrid(grid)

    await screen.findByRole('button', { name: 'Quitar de favoritos' })
    fireEvent.click(screen.getByRole('button', { name: 'Agregar a favoritos' }))

    await waitFor(() =>
      expect(apiClient.post).toHaveBeenCalledWith('/watchlist/favorites', {
        media_type: mediaType,
        media_id: expect.any(String),
      }),
    )
  })
})
