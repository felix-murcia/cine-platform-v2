import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { QueryClient } from '@tanstack/react-query'
import { MovieCard } from './MovieCard'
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

const POSTER = 'data:image/avif;base64,AAAA'

function renderCard(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>)
}

beforeEach(() => {
  vi.clearAllMocks()
  mockGet.mockImplementation(async (url: string) => {
    if (url.includes('/poster')) return { poster: POSTER }
    return { favorite: false }
  })
})

describe('MovieCard estructura', () => {
  it('coloca el póster encima del título y sin scroll interno', async () => {
    renderCard(
      <MovieCard
        id="m1"
        title="Pelicula"
        has_poster
        year={2024}
        genre="Drama"
      />
    )

    const frame = screen.getByTestId('poster-frame')
    const title = screen.getByTestId('media-title')
    const body = screen.getByTestId('card-body')

    expect(frame.compareDocumentPosition(title) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(body.className).toContain('overflow-hidden')
    expect(body.className).not.toContain('overflow-y-auto')
    expect(body.className).not.toContain('overflow-auto')
    expect(frame.className).toContain('poster-frame')
  })

  it('carga el póster con blur-up y lo revela al terminar', async () => {
    renderCard(<MovieCard id="m1" title="Pelicula" has_poster />)

    await waitFor(() =>
      expect(screen.getByTestId('poster-image')).toHaveAttribute('src', POSTER)
    )
    expect(screen.getByTestId('poster-image').className).not.toContain('loaded')

    fireEvent.load(screen.getByTestId('poster-image'))

    expect(screen.getByTestId('poster-image').className).toContain('loaded')
    expect(screen.getByTestId('poster-placeholder')).toBeInTheDocument()
  })

  it('usa la imagen por defecto cuando no hay póster', () => {
    renderCard(<MovieCard id="m2" title="Sin poster" has_poster={false} />)

    const image = screen.getByTestId('poster-image')
    expect(image).toHaveAttribute('src', '/images/default.avif')
  })
})

describe('MovieCard badges', () => {
  it('muestra fecha de adición e idioma', async () => {
    renderCard(
      <MovieCard
        id="m3"
        title="Nueva"
        created_at={new Date().toISOString()}
        language="Spanish"
      />
    )

    expect(screen.getByTestId('date-badge')).toHaveTextContent('HOY')
    expect(screen.getByTestId('lang-badge')).toHaveTextContent('Español')
  })

  it('no muestra badge de fecha para contenido antiguo', () => {
    const old = new Date()
    old.setDate(old.getDate() - 30)

    renderCard(
      <MovieCard id="m4" title="Antigua" created_at={old.toISOString()} language="English" />
    )

    expect(screen.queryByTestId('date-badge')).not.toBeInTheDocument()
    expect(screen.getByTestId('lang-badge')).toHaveTextContent('Inglés')
  })
})
