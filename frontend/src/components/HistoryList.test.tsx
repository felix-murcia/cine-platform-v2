import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { HistoryList } from '@/components/HistoryList'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)

const renderWithQueryClient = (component: React.ReactElement) => {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
})

describe('HistoryList', () => {
  it('renderiza lista de historial de reproducción', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === '/player/progress/u1') {
        return Promise.resolve([
          { id: 'p1', user_id: 'u1', media_type: 'movie', media_id: 'm1', position: 300, duration: 3600, is_completed: false, watch_count: 2 },
          { id: 'p2', user_id: 'u1', media_type: 'movie', media_id: 'm2', position: 7200, duration: 7200, is_completed: true, watch_count: 1 },
        ] as any)
      }
      if (url === '/catalog/movies/m1') {
        return Promise.resolve({ id: 'm1', title: 'Pelicula 1', poster: '/p1.jpg' } as any)
      }
      if (url === '/catalog/movies/m2') {
        return Promise.resolve({ id: 'm2', title: 'Pelicula 2', poster: '/p2.jpg' } as any)
      }
      return Promise.resolve(null)
    })

    renderWithQueryClient(<HistoryList userId="u1" />)

    await waitFor(() => {
      expect(screen.getByText('Pelicula 1')).toBeInTheDocument()
      expect(screen.getByText('Pelicula 2')).toBeInTheDocument()
    })

    expect(mockGet).toHaveBeenCalledWith('/player/progress/u1')
  })

  it('muestra estado vacío cuando no hay historial', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === '/player/progress/u1') {
        return Promise.resolve([] as any)
      }
      return Promise.resolve(null)
    })

    renderWithQueryClient(<HistoryList userId="u1" />)

    await waitFor(() => {
      expect(screen.getByText(/no hay historial/i)).toBeInTheDocument()
    })
  })
})
