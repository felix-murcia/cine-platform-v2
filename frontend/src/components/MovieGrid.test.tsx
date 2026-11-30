import { describe, it, expect, vi, beforeEach, beforeAll, afterAll } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { QueryClient } from '@tanstack/react-query'
import { MovieGrid } from './MovieGrid'
import { apiClient } from '@/lib/api'

// Mock IntersectionObserver for jsdom
class MockIntersectionObserver {
  static instances: MockIntersectionObserver[] = []
  
  callback: IntersectionObserverCallback
  elements: Set<Element> = new Set()
  rootMargin = '0px'

  constructor(callback: IntersectionObserverCallback, options?: IntersectionObserverInit) {
    this.callback = callback
    if (options?.rootMargin) this.rootMargin = options.rootMargin
    MockIntersectionObserver.instances.push(this)
  }

  observe = vi.fn((element: Element) => {
    this.elements.add(element)
  })

  unobserve = vi.fn((element: Element) => {
    this.elements.delete(element)
  })

  disconnect = vi.fn(() => {
    this.elements.clear()
  })

  takeRecords = vi.fn(() => [])

  triggerIntersection(entries: IntersectionObserverEntry[]) {
    this.callback(entries, this as unknown as IntersectionObserver)
  }
}

const originalIntersectionObserver = global.IntersectionObserver

beforeAll(() => {
  global.IntersectionObserver = MockIntersectionObserver as unknown as typeof IntersectionObserver
})

afterAll(() => {
  global.IntersectionObserver = originalIntersectionObserver
})

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)

function renderGrid(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>)
}

function triggerPosterLoad() {
  const images = screen.getAllByTestId('poster-image')
  images.forEach((img) => fireEvent.load(img))
}

const MOCK_MOVIES = [
  { id: '1', title: 'Movie A', year: 2023, genre: 'Drama', has_poster: false, is_watched: false },
  { id: '2', title: 'Movie B', year: 2022, genre: 'Action', has_poster: false, is_watched: true },
  { id: '3', title: 'Movie C', year: 2024, genre: 'Comedy', has_poster: false, is_watched: false },
]

const MOCK_PAGE = {
  items: MOCK_MOVIES,
  total: 100,
  limit: 20,
  offset: 0,
}

const MOCK_PAGE_2 = {
  items: [
    { id: '4', title: 'Movie D', year: 2021, genre: 'Horror', has_poster: false, is_watched: false },
    { id: '5', title: 'Movie E', year: 2020, genre: 'Sci-Fi', has_poster: false, is_watched: true },
  ],
  total: 100,
  limit: 20,
  offset: 20,
}

describe('MovieGrid', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGet.mockResolvedValue(MOCK_PAGE)
  })

  it('renders grid layout (not carousel)', async () => {
    renderGrid(<MovieGrid />)

    const grid = await screen.findByTestId('movie-grid')
    expect(grid).toBeInTheDocument()
    expect(grid).not.toHaveClass('carousel-track')
  })

  it('fetches movies on mount', async () => {
    renderGrid(<MovieGrid />)

    await waitFor(() => {
      expect(mockGet).toHaveBeenCalledWith(
        expect.stringContaining('/catalog/movies?limit=20&offset=0')
      )
    })
  })

  it('renders movie cards', async () => {
    renderGrid(<MovieGrid />)

    await waitFor(() => {
      expect(screen.getByText('Movie A')).toBeInTheDocument()
      expect(screen.getByText('Movie B')).toBeInTheDocument()
      expect(screen.getByText('Movie C')).toBeInTheDocument()
    })
  })

  it('pasa el progreso a la tarjeta sin cambiar el orden', async () => {
    mockGet.mockResolvedValue({
      ...MOCK_PAGE,
      items: [MOCK_MOVIES[0], { ...MOCK_MOVIES[2], progress_percent: 40 }],
    })
    renderGrid(<MovieGrid />)

    const bar = await screen.findByRole('progressbar')
    const items = screen.getAllByRole('listitem')
    expect(items[1]).toContainElement(bar)
  })

  it('shows watched badge on watched movies', async () => {
    renderGrid(<MovieGrid />)

    await waitFor(() => {
      expect(screen.getByText('Movie B')).toBeInTheDocument()
    })
    triggerPosterLoad()

    await waitFor(() => {
      expect(screen.getByText('Movie B').closest('[data-testid="media-card"]')).toContainHTML('Vista')
    })
  })

  it('does not show watched badge on unwatched movies', async () => {
    renderGrid(<MovieGrid />)

    await waitFor(() => {
      expect(screen.getByText('Movie A')).toBeInTheDocument()
    })
    triggerPosterLoad()

    await waitFor(() => {
      const movieA = screen.getByText('Movie A').closest('[data-testid="media-card"]')
      expect(movieA).not.toContainHTML('Vista')
    })
  })

  it('does not show pagination controls', async () => {
    renderGrid(<MovieGrid />)

    await waitFor(() => {
      expect(screen.queryByTestId('pagination')).not.toBeInTheDocument()
    })
  })

  it('fetches next page when scrolling to end (infinite scroll)', async () => {
    mockGet
      .mockResolvedValueOnce(MOCK_PAGE)
      .mockResolvedValueOnce(MOCK_PAGE_2)

    renderGrid(<MovieGrid />)

    // Wait for initial load
    await waitFor(() => {
      expect(screen.getByText('Movie A')).toBeInTheDocument()
    })

    // Find the sentinel element at the end of the list
    const sentinel = screen.getByTestId('infinite-scroll-sentinel')
    expect(sentinel).toBeInTheDocument()

    // Get the mock observer instance and trigger intersection
    const observerInstances = (global.IntersectionObserver as unknown as { instances: MockIntersectionObserver[] }).instances
    const observer = observerInstances?.[observerInstances.length - 1]
    
    if (observer) {
      observer.triggerIntersection([
        { isIntersecting: true, target: sentinel } as unknown as IntersectionObserverEntry
      ])
    }

    // Wait for next page to be fetched
    await waitFor(() => {
      expect(mockGet).toHaveBeenCalledTimes(2)
      expect(mockGet).toHaveBeenCalledWith(
        expect.stringContaining('offset=20')
      )
    })

    // Verify new movies are rendered
    await waitFor(() => {
      expect(screen.getByText('Movie D')).toBeInTheDocument()
      expect(screen.getByText('Movie E')).toBeInTheDocument()
    })
  })

  it('has sort toolbar', async () => {
    renderGrid(<MovieGrid />)

    await waitFor(() => {
      expect(screen.getByTestId('sort-toolbar')).toBeInTheDocument()
      expect(screen.getByTestId('sort-select')).toBeInTheDocument()
    })
  })

  it('does not render duplicate movies when pages share an id', async () => {
    const page1 = {
      items: [
        { id: '1', title: 'Movie A', year: 2023, genre: 'Drama', has_poster: false, is_watched: false },
        { id: '2', title: 'Movie B', year: 2022, genre: 'Action', has_poster: false, is_watched: true },
      ],
      total: 100,
      limit: 20,
      offset: 0,
    }
    const page2 = {
      items: [
        { id: '2', title: 'Movie B dup', year: 2022, genre: 'Action', has_poster: false, is_watched: true },
        { id: '3', title: 'Movie C', year: 2024, genre: 'Comedy', has_poster: false, is_watched: false },
      ],
      total: 100,
      limit: 20,
      offset: 20,
    }

    // Responde segun el offset de cada pagina; favoritos de MovieCard no
    // interferen porque no hay usuario autenticado en estos tests.
    mockGet.mockImplementation(async (url: string) => {
      if (url.includes('offset=20')) return page2
      return page1
    })

    renderGrid(<MovieGrid />)

    await waitFor(() => {
      expect(screen.getByText('Movie A')).toBeInTheDocument()
    })

    // Trigger infinite scroll to load page 2
    const sentinel = screen.getByTestId('infinite-scroll-sentinel')
    const observerInstances = (global.IntersectionObserver as unknown as { instances: MockIntersectionObserver[] }).instances
    const observer = observerInstances?.[observerInstances.length - 1]
    if (observer) {
      observer.triggerIntersection([
        { isIntersecting: true, target: sentinel } as unknown as IntersectionObserverEntry
      ])
    }

    await waitFor(() => {
      expect(screen.getByText('Movie C')).toBeInTheDocument()
    })

    // 'Movie B' aparece en ambas paginas: si no hay deduplicacion, se
    // renderizan 4 cards (1, 2, 2, 3). Con deduplicacion: 3 (1, 2, 3).
    const cards = screen.getAllByTestId('media-card')
    expect(cards.length).toBe(3)
  })
})