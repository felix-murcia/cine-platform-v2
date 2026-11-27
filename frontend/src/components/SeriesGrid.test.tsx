import { describe, it, expect, vi, beforeEach, beforeAll, afterAll } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { QueryClient } from '@tanstack/react-query'
import { SeriesGrid } from './SeriesGrid'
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

const MOCK_SERIES = [
  { id: '1', name: 'Serie A', year_start: 2023, genre: 'Drama', is_watched: false },
  { id: '2', name: 'Serie B', year_start: 2022, genre: 'Action', is_watched: true },
  { id: '3', name: 'Serie C', year_start: 2024, genre: 'Comedy', is_watched: false },
]

const MOCK_PAGE = {
  items: MOCK_SERIES,
  total: 100,
  limit: 20,
  offset: 0,
}

const MOCK_PAGE_2 = {
  items: [
    { id: '4', name: 'Serie D', year_start: 2021, genre: 'Horror', is_watched: false },
    { id: '5', name: 'Serie E', year_start: 2020, genre: 'Sci-Fi', is_watched: true },
  ],
  total: 100,
  limit: 20,
  offset: 20,
}

describe('SeriesGrid', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    MockIntersectionObserver.instances = []
    mockGet.mockResolvedValue(MOCK_PAGE)
  })

  it('renders grid layout (not carousel)', async () => {
    renderGrid(<SeriesGrid />)

    const grid = await screen.findByTestId('series-grid')
    expect(grid).toBeInTheDocument()
    expect(grid).not.toHaveClass('carousel-track')
  })

  it('fetches series on mount', async () => {
    renderGrid(<SeriesGrid />)

    await waitFor(() => {
      expect(mockGet).toHaveBeenCalledWith(
        expect.stringContaining('/catalog/series?limit=20&offset=0')
      )
    })
  })

  it('renders series cards', async () => {
    renderGrid(<SeriesGrid />)

    await waitFor(() => {
      expect(screen.getByText('Serie A')).toBeInTheDocument()
      expect(screen.getByText('Serie B')).toBeInTheDocument()
      expect(screen.getByText('Serie C')).toBeInTheDocument()
    })
  })

  it('shows watched badge on watched series', async () => {
    renderGrid(<SeriesGrid />)

    await waitFor(() => {
      expect(screen.getByText('Serie B')).toBeInTheDocument()
    })
    triggerPosterLoad()

    await waitFor(() => {
      expect(screen.getByText('Serie B').closest('[data-testid="media-card"]')).toContainHTML('Vista')
    })
  })

  it('does not show pagination controls', async () => {
    renderGrid(<SeriesGrid />)

    await waitFor(() => {
      expect(screen.queryByTestId('pagination')).not.toBeInTheDocument()
    })
  })

  it('fetches next page when scrolling to end (infinite scroll)', async () => {
    mockGet
      .mockResolvedValueOnce(MOCK_PAGE)
      .mockResolvedValueOnce(MOCK_PAGE_2)

    renderGrid(<SeriesGrid />)

    // Wait for initial load
    await waitFor(() => {
      expect(screen.getByText('Serie A')).toBeInTheDocument()
    })

    // Find the sentinel element at the end of the list
    const sentinel = screen.getByTestId('infinite-scroll-sentinel')
    expect(sentinel).toBeInTheDocument()

    // Get the mock observer instance and trigger intersection
    const observerInstances = MockIntersectionObserver.instances
    const observer = observerInstances[observerInstances.length - 1]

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

    // Verify new series are rendered
    await waitFor(() => {
      expect(screen.getByText('Serie D')).toBeInTheDocument()
      expect(screen.getByText('Serie E')).toBeInTheDocument()
    })
  })

  it('has sort toolbar', async () => {
    renderGrid(<SeriesGrid />)

    await waitFor(() => {
      expect(screen.getByTestId('sort-toolbar')).toBeInTheDocument()
      expect(screen.getByTestId('sort-select')).toBeInTheDocument()
    })
  })

  it('does not render duplicate series when pages share an id', async () => {
    const page1 = {
      items: [
        { id: '1', name: 'Serie A', year_start: 2023, genre: 'Drama', is_watched: false },
        { id: '2', name: 'Serie B', year_start: 2022, genre: 'Action', is_watched: true },
      ],
      total: 100,
      limit: 20,
      offset: 0,
    }
    const page2 = {
      items: [
        { id: '2', name: 'Serie B dup', year_start: 2022, genre: 'Action', is_watched: true },
        { id: '3', name: 'Serie C', year_start: 2024, genre: 'Comedy', is_watched: false },
      ],
      total: 100,
      limit: 20,
      offset: 20,
    }

    mockGet.mockImplementation(async (url: string) => {
      if (url.includes('offset=20')) return page2
      return page1
    })

    renderGrid(<SeriesGrid />)

    await waitFor(() => {
      expect(screen.getByText('Serie A')).toBeInTheDocument()
    })

    const sentinel = screen.getByTestId('infinite-scroll-sentinel')
    const observerInstances = MockIntersectionObserver.instances
    const observer = observerInstances[observerInstances.length - 1]
    if (observer) {
      observer.triggerIntersection([
        { isIntersecting: true, target: sentinel } as unknown as IntersectionObserverEntry
      ])
    }

    await waitFor(() => {
      expect(screen.getByText('Serie C')).toBeInTheDocument()
    })

    // 'Serie B' aparece en ambas paginas: sin deduplicacion serían 4 cards.
    const cards = screen.getAllByTestId('media-card')
    expect(cards.length).toBe(3)
  })
})