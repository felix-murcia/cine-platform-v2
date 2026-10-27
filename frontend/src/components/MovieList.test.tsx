import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { MovieList } from '@/components/MovieList'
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

describe('MovieList', () => {
  it('renderiza lista de películas con MovieCard', async () => {
    mockGet.mockResolvedValue({
      items: [
        { id: '1', title: 'Movie 1', poster: '/poster1.jpg', year: 2023, genre: 'Drama' },
        { id: '2', title: 'Movie 2', poster: '/poster2.jpg', year: 2022, genre: 'Comedia' },
      ],
      total: 2,
      limit: 20,
      offset: 0,
    } as any)

    renderWithQueryClient(<MovieList />)

    await waitFor(() => {
      expect(screen.getByText('Movie 1')).toBeInTheDocument()
      expect(screen.getByText('Movie 2')).toBeInTheDocument()
    })

    expect(mockGet).toHaveBeenCalledWith(
      expect.stringContaining('/catalog/movies')
    )
  })

  it('muestra estado de carga mientras obtiene datos', () => {
    mockGet.mockResolvedValue(new Promise(() => {}))

    renderWithQueryClient(<MovieList />)

    expect(screen.getByText(/cargando catálogo/i)).toBeInTheDocument()
  })
})
