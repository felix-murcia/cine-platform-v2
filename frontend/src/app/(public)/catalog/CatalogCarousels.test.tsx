import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent, act } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { QueryClient } from '@tanstack/react-query'
import { Suspense } from 'react'
import { GenreCarousels, GenreCarousel } from './CatalogCarousels'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
  },
}))
vi.mock('@/stores/authStore', () => ({
  useAuthStore: () => ({ user: null, isLoading: false }),
}))

const mockGet = vi.mocked(apiClient.get)

const GENRE = 'terror'
const PAGE_SIZE = 20

function buildMovies(total: number) {
  return Array.from({ length: total }, (_, i) => ({
    id: `m${i}`,
    title: `Terror ${i}`,
    genre: 'terror',
    year: 2000 + i,
    has_poster: true,
    poster: null,
  }))
}

function renderWithSuspense(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <Suspense fallback={<div data-testid="fallback">cargando...</div>}>
        {ui}
      </Suspense>
    </QueryClientProvider>
  )
}

describe('GenreCarousels paginación', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGet.mockReset()
  })

  it('renderiza máximo 20 tarjetas y muestra botón "Cargar más"', async () => {
    mockGet.mockResolvedValue({ [GENRE]: buildMovies(25) })

    renderWithSuspense(<GenreCarousels />)

    await waitFor(() => {
      expect(screen.getByText('Terror 0')).toBeInTheDocument()
    })

    // Nunca más de 20 tarjetas a la vez
    expect(screen.queryAllByTestId('media-card').length).toBeLessThanOrEqual(
      PAGE_SIZE,
    )

    // Botón de cargar más presente mientras queden páginas
    expect(screen.getByText(/cargar más/i)).toBeInTheDocument()

    // Al avanzar de página se renderiza la siguiente porción (≤20)
    fireEvent.click(screen.getByText(/cargar más/i))
    await waitFor(() => {
      expect(screen.getByText('Terror 20')).toBeInTheDocument()
    })
    expect(screen.queryAllByTestId('media-card').length).toBeLessThanOrEqual(
      PAGE_SIZE,
    )
    expect(screen.queryByText('Terror 0')).not.toBeInTheDocument()
  })

  it('no muestra botón "Cargar más" cuando no hay más páginas', async () => {
    mockGet.mockResolvedValue({ [GENRE]: buildMovies(20) })

    renderWithSuspense(<GenreCarousels />)

    await waitFor(() => {
      expect(screen.getByText('Terror 0')).toBeInTheDocument()
    })

    expect(screen.queryAllByTestId('media-card').length).toBeLessThanOrEqual(
      PAGE_SIZE,
    )
    expect(screen.queryByText(/cargar más/i)).not.toBeInTheDocument()
  })

  it('no crashea al pasar de lista vacía a lista con películas', async () => {
    mockGet.mockResolvedValue({ [GENRE]: [] })

    const client = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    })

    render(
      <QueryClientProvider client={client}>
        <Suspense fallback={<div data-testid="fallback">cargando...</div>}>
          <GenreCarousel genre={GENRE} />
        </Suspense>
      </QueryClientProvider>,
    )

    await waitFor(() => expect(mockGet).toHaveBeenCalled())

    // La misma instancia montada recibe datos: el número de hooks no puede cambiar.
    act(() => {
      client.setQueryData(['movies-by-genre'], { [GENRE]: buildMovies(2) })
    })

    await waitFor(() => {
      expect(screen.getByText('Terror 0')).toBeInTheDocument()
    })
  })
})
