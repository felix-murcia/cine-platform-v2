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
  it('tiene estructura correcta: link > card > póster + título', () => {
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

    // El contenedor es un Link que navega a la película
    expect(link).toBeInTheDocument()
    expect(link).toHaveAttribute('href', '/movies/m1')

    // La tarjeta existe y contiene póster y título
    expect(card).toBeInTheDocument()
    expect(screen.getByTestId('poster-placeholder')).toBeInTheDocument()
    expect(screen.getByTestId('poster-image')).toBeInTheDocument()
    expect(screen.getByTestId('media-title')).toHaveTextContent('Pelicula')
    expect(screen.getByTestId('media-year')).toHaveTextContent('(2024)')
  })

  it('muestra el año al lado del título: Pelicula (2024)', () => {
    renderCard(
      <MovieCard
        id="m1"
        title="Pelicula"
        has_poster
        year={2024}
        genre="Drama"
      />
    )

    expect(screen.getByTestId('media-title')).toHaveTextContent('Pelicula')
    expect(screen.getByTestId('media-year')).toHaveTextContent('(2024)')
  })

  it('no muestra año cuando no lo hay', () => {
    renderCard(<MovieCard id="m2" title="Sin año" has_poster={false} />)

    expect(screen.getByTestId('media-title')).toHaveTextContent('Sin año')
    expect(screen.queryByTestId('media-year')).not.toBeInTheDocument()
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

    const placeholder = screen.getByTestId('poster-placeholder')
    const title = screen.getByTestId('media-title')

    // El placeholder del póster debe estar antes que el título en el DOM
    expect(placeholder.compareDocumentPosition(title) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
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
  function renderAndLoad(ui: React.ReactElement) {
    const { container } = renderCard(ui)
    fireEvent.load(screen.getByTestId('poster-image'))
    return container
  }

  it('muestra badge HOY para película añadida hoy', () => {
    renderAndLoad(
      <MovieCard
        id="m3"
        title="Nueva"
        created_at={new Date().toISOString()}
        language="Spanish"
      />
    )

    expect(screen.getByTestId('date-badge')).toHaveTextContent('HOY')
    expect(screen.getByTestId('date-badge')).toBeInTheDocument()
  })

  it('muestra badge AYER para película añadida ayer', () => {
    const yesterday = new Date()
    yesterday.setDate(yesterday.getDate() - 1)

    renderAndLoad(
      <MovieCard
        id="m4"
        title="Ayer"
        created_at={yesterday.toISOString()}
        language="English"
      />
    )

    expect(screen.getByTestId('date-badge')).toHaveTextContent('AYER')
    expect(screen.getByTestId('date-badge')).toBeInTheDocument()
  })

  it('muestra badge HACE N DÍAS para hasta 7 días', () => {
    const threeDaysAgo = new Date()
    threeDaysAgo.setDate(threeDaysAgo.getDate() - 3)

    renderAndLoad(
      <MovieCard
        id="m5"
        title="Hace 3 dias"
        created_at={threeDaysAgo.toISOString()}
      />
    )

    expect(screen.getByTestId('date-badge')).toHaveTextContent('HACE 3 DÍAS')
    expect(screen.getByTestId('date-badge')).toBeInTheDocument()
  })

  it('no muestra badge de fecha para contenido antiguo (>7 días)', () => {
    const old = new Date()
    old.setDate(old.getDate() - 30)

    renderAndLoad(
      <MovieCard id="m6" title="Antigua" created_at={old.toISOString()} />
    )

    expect(screen.queryByTestId('date-badge')).not.toBeInTheDocument()
  })

  it('muestra badge de idioma Español', () => {
    renderAndLoad(
      <MovieCard id="m7" title="Español" language="Spanish" />
    )

    expect(screen.getByTestId('lang-badge')).toHaveTextContent('Español')
    expect(screen.getByTestId('lang-badge')).toBeInTheDocument()
  })

  it('muestra badge de idioma Inglés', () => {
    renderAndLoad(
      <MovieCard id="m8" title="Inglés" language="English" />
    )

    expect(screen.getByTestId('lang-badge')).toHaveTextContent('Inglés')
    expect(screen.getByTestId('lang-badge')).toBeInTheDocument()
  })

  it('no muestra badge de idioma cuando no hay idioma', () => {
    renderAndLoad(<MovieCard id="m9" title="Sin idioma" />)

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

describe('MovieCard watched indicator', () => {
  function renderAndLoad(ui: React.ReactElement) {
    renderCard(ui)
    fireEvent.load(screen.getByTestId('poster-image'))
  }

  it('shows WatchedBadge when is_watched is true', () => {
    renderAndLoad(
      <MovieCard
        id="m10"
        title="Watched"
        is_watched={true}
      />
    )

    expect(screen.getByTestId('watched-badge')).toBeInTheDocument()
    expect(screen.getByTestId('watched-badge')).toHaveAccessibleName('Vista')
  })

  it('does not show WatchedBadge when is_watched is false', () => {
    renderAndLoad(
      <MovieCard
        id="m11"
        title="Not Watched"
        is_watched={false}
      />
    )

    expect(screen.queryByTestId('watched-badge')).not.toBeInTheDocument()
  })

  it('does not show WatchedBadge when is_watched is not provided', () => {
    renderAndLoad(
      <MovieCard
        id="m12"
        title="Default"
      />
    )

    expect(screen.queryByTestId('watched-badge')).not.toBeInTheDocument()
  })
})

describe('MovieCard progress bar', () => {
  it('muestra cuánto lleva una película a medias', () => {
    renderCard(<MovieCard id="p1" title="A medias" progress_percent={40} />)

    const bar = screen.getByRole('progressbar', { name: 'Película a medias' })
    expect(bar).toHaveAttribute('aria-valuenow', '40')
    expect(bar.firstElementChild).toHaveStyle({ width: '40%' })
  })

  it('no muestra barra si no está empezada', () => {
    renderCard(<MovieCard id="p2" title="Nueva" />)

    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
  })
})
