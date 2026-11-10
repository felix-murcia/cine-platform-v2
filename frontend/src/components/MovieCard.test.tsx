import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor, fireEvent, act } from '@testing-library/react'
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
  it('tiene ancho fijo (200px) y alto fijo sin scroll interno', () => {
    renderCard(
      <MovieCard
        id="m1"
        title="Pelicula"
        has_poster
        year={2024}
        genre="Drama"
      />
    )

    const card = screen.getByTestId('media-card')
    const link = card.parentElement as HTMLAnchorElement

    // El contenedor Link debe tener ancho fijo 200px (via Tailwind)
    expect(link).toHaveClass('w-[200px]')
    expect(link).toHaveClass('flex-shrink-0')

    // La tarjeta no debe tener scroll interno (overflow-hidden via Tailwind)
    expect(card).toHaveClass('overflow-hidden')
  })

  it('póster arriba, título abajo (orden visual correcto)', () => {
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

    // El frame del póster debe estar antes que el título en el DOM
    expect(frame.compareDocumentPosition(title) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  })

  it('carga el póster con blur-up y lo revela al terminar', async () => {
    renderCard(<MovieCard id="m1" title="Pelicula" has_poster />)

    await waitFor(() =>
      expect(screen.getByTestId('poster-image')).toHaveAttribute(
        'src',
        '/api/v1/catalog/movies/m1/poster'
      )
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
  it('muestra badge HOY para película añadida hoy', () => {
    renderCard(
      <MovieCard
        id="m3"
        title="Nueva"
        created_at={new Date().toISOString()}
        language="Spanish"
      />
    )

    expect(screen.getByTestId('date-badge')).toHaveTextContent('HOY')
    expect(screen.getByTestId('date-badge')).toHaveClass('hoy')
  })

  it('muestra badge AYER para película añadida ayer', () => {
    const yesterday = new Date()
    yesterday.setDate(yesterday.getDate() - 1)

    renderCard(
      <MovieCard
        id="m4"
        title="Ayer"
        created_at={yesterday.toISOString()}
        language="English"
      />
    )

    expect(screen.getByTestId('date-badge')).toHaveTextContent('AYER')
    expect(screen.getByTestId('date-badge')).toHaveClass('ayer')
  })

  it('muestra badge HACE N DÍAS para hasta 7 días', () => {
    const threeDaysAgo = new Date()
    threeDaysAgo.setDate(threeDaysAgo.getDate() - 3)

    renderCard(
      <MovieCard
        id="m5"
        title="Hace 3 dias"
        created_at={threeDaysAgo.toISOString()}
      />
    )

    expect(screen.getByTestId('date-badge')).toHaveTextContent('HACE 3 DÍAS')
    expect(screen.getByTestId('date-badge')).toHaveClass('semana')
  })

  it('no muestra badge de fecha para contenido antiguo (>7 días)', () => {
    const old = new Date()
    old.setDate(old.getDate() - 30)

    renderCard(
      <MovieCard id="m6" title="Antigua" created_at={old.toISOString()} />
    )

    expect(screen.queryByTestId('date-badge')).not.toBeInTheDocument()
  })

  it('muestra badge de idioma Español', () => {
    renderCard(
      <MovieCard id="m7" title="Español" language="Spanish" />
    )

    expect(screen.getByTestId('lang-badge')).toHaveTextContent('Español')
    expect(screen.getByTestId('lang-badge')).toHaveClass('lang-es')
  })

  it('muestra badge de idioma Inglés', () => {
    renderCard(
      <MovieCard id="m8" title="Inglés" language="English" />
    )

    expect(screen.getByTestId('lang-badge')).toHaveTextContent('Inglés')
    expect(screen.getByTestId('lang-badge')).toHaveClass('lang-en')
  })

  it('no muestra badge de idioma cuando no hay idioma', () => {
    renderCard(<MovieCard id="m9" title="Sin idioma" />)

    expect(screen.queryByTestId('lang-badge')).not.toBeInTheDocument()
  })
})

describe('MovieCard lazy loading de póster', () => {
  class MockIntersectionObserver {
    static instances: MockIntersectionObserver[] = []
    callback: IntersectionObserverCallback
    elements: Element[] = []

    constructor(callback: IntersectionObserverCallback) {
      this.callback = callback
      MockIntersectionObserver.instances.push(this)
    }

    observe(element: Element) {
      this.elements.push(element)
    }

    unobserve() {}

    disconnect() {}

    takeRecords(): IntersectionObserverEntry[] {
      return []
    }
  }

  beforeEach(() => {
    MockIntersectionObserver.instances = []
    vi.stubGlobal('IntersectionObserver', MockIntersectionObserver)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('no pide el póster hasta que la tarjeta entra en pantalla', async () => {
    renderCard(<MovieCard id="lazy1" title="Lazy" has_poster />)

    const image = screen.getByTestId('poster-image')
    expect(image).toHaveAttribute('src', '/images/default.avif')
    expect(MockIntersectionObserver.instances).toHaveLength(1)

    const observer = MockIntersectionObserver.instances[0]
    act(() => {
      observer.callback(
        [
          {
            isIntersecting: true,
            target: observer.elements[0],
          } as IntersectionObserverEntry,
        ],
        observer as unknown as IntersectionObserver,
      )
    })

    await waitFor(() =>
      expect(screen.getByTestId('poster-image')).toHaveAttribute(
        'src',
        '/api/v1/catalog/movies/lazy1/poster',
      ),
    )
  })
})