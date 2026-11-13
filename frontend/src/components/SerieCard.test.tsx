import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClientProvider, QueryClient } from '@tanstack/react-query'
import { SerieCard } from './SerieCard'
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

function renderCard(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>)
}

beforeEach(() => {
  vi.clearAllMocks()
  mockGet.mockResolvedValue({ favorite: false })
})

describe('SerieCard', () => {
  function renderAndLoad(ui: React.ReactElement) {
    renderCard(ui)
    fireEvent.load(screen.getByTestId('poster-image'))
  }

  it('tiene ancho fijo (200px) y alto fijo sin scroll interno', () => {
    renderCard(
      <SerieCard
        id="s1"
        name="Serie"
        poster="data:image/avif;base64,AAAA"
        year_start={2023}
        genre="Drama"
      />
    )

    const carouselItem = screen.getByTestId('media-card').parentElement?.parentElement as HTMLElement
    expect(carouselItem).toHaveStyle('width: 200px')
    expect(carouselItem).toHaveStyle('flex-shrink: 0')

    const card = screen.getByTestId('media-card')
    // La tarjeta no debe tener scroll interno (overflow-hidden via Tailwind)
    expect(card).toHaveClass('overflow-hidden')
  })

  it('póster arriba, título abajo (orden visual correcto)', () => {
    renderCard(
      <SerieCard
        id="s1"
        name="Serie"
        poster="data:image/avif;base64,AAAA"
        year_start={2023}
        genre="Drama"
      />
    )

    const placeholder = screen.getByTestId('poster-placeholder')
    const title = screen.getByTestId('media-title')

    expect(placeholder.compareDocumentPosition(title) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  })

  it('revela el póster al cargar (blur-up)', () => {
    renderCard(
      <SerieCard id="s2" name="Serie" poster="data:image/avif;base64,AAAA" />
    )

    const image = screen.getByTestId('poster-image')
    expect(image.className).not.toContain('loaded')

    fireEvent.load(image)

    expect(screen.getByTestId('poster-image').className).toContain('loaded')
  })

  it('muestra badge HOY para serie añadida hoy', () => {
    renderAndLoad(
      <SerieCard
        id="s3"
        name="Serie nueva"
        created_at={new Date().toISOString()}
      />
    )

    expect(screen.getByTestId('date-badge')).toHaveTextContent('HOY')
    expect(screen.getByTestId('date-badge')).toHaveClass('hoy')
  })

  it('muestra badge de idioma Inglés', () => {
    renderAndLoad(
      <SerieCard
        id="s4"
        name="Serie en inglés"
        language="English"
      />
    )

    expect(screen.getByTestId('lang-badge')).toHaveTextContent('Inglés')
    expect(screen.getByTestId('lang-badge')).toHaveClass('lang-en')
  })

  it('muestra badge de idioma Español', () => {
    renderAndLoad(
      <SerieCard
        id="s5"
        name="Serie en español"
        language="Spanish"
      />
    )

    expect(screen.getByTestId('lang-badge')).toHaveTextContent('Español')
    expect(screen.getByTestId('lang-badge')).toHaveClass('lang-es')
  })
})