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
  it('coloca el póster encima del título y sin scroll interno', () => {
    renderCard(
      <SerieCard
        id="s1"
        name="Serie"
        poster="data:image/avif;base64,AAAA"
        year_start={2023}
        genre="Drama"
      />
    )

    const frame = screen.getByTestId('poster-frame')
    const title = screen.getByTestId('media-title')
    const body = screen.getByTestId('card-body')

    expect(frame.compareDocumentPosition(title) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(body.className).toContain('overflow-hidden')
    expect(body.className).not.toContain('overflow-y-auto')
  })

  it('revela el póster al cargar', () => {
    renderCard(
      <SerieCard id="s2" name="Serie" poster="data:image/avif;base64,AAAA" />
    )

    const image = screen.getByTestId('poster-image')
    expect(image.className).not.toContain('loaded')

    fireEvent.load(image)

    expect(screen.getByTestId('poster-image').className).toContain('loaded')
  })

  it('muestra fecha de adición', () => {
    renderCard(
      <SerieCard
        id="s3"
        name="Serie nueva"
        created_at={new Date().toISOString()}
      />
    )

    expect(screen.getByTestId('date-badge')).toHaveTextContent('HOY')
  })
})
