import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { AdminMovieList } from '@/components/AdminMovieList'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    delete: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)
const mockDelete = vi.mocked(apiClient.delete)

vi.spyOn(window, 'confirm').mockReturnValue(true)

const renderWithQueryClient = (component: React.ReactElement) => {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
})

describe('AdminMovieList', () => {
  it('renderiza lista de películas con botón eliminar', async () => {
    mockGet.mockResolvedValue({
      items: [
        { id: 'm1', title: 'Movie 1', poster: '/p1.jpg', year: 2023, genre: 'Drama' },
        { id: 'm2', title: 'Movie 2', poster: '/p2.jpg', year: 2022, genre: 'Comedia' },
      ],
      total: 2,
      limit: 20,
      offset: 0,
    } as any)
    mockDelete.mockResolvedValue(undefined)

    renderWithQueryClient(<AdminMovieList />)

    await waitFor(() => {
      expect(screen.getByText('Movie 1')).toBeInTheDocument()
      expect(screen.getByText('Movie 2')).toBeInTheDocument()
    })

    expect(mockGet).toHaveBeenCalledWith(
      expect.stringContaining('/catalog/movies')
    )
  })

  it('elimina una película al hacer clic en eliminar', async () => {
    mockGet.mockResolvedValue({
      items: [{ id: 'm1', title: 'Movie 1', poster: '/p1.jpg', year: 2023, genre: 'Drama' }],
      total: 1, limit: 20, offset: 0,
    } as any)
    mockDelete.mockResolvedValue(undefined)

    renderWithQueryClient(<AdminMovieList />)

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /eliminar/i })).toBeInTheDocument()
    })

    fireEvent.click(screen.getByRole('button', { name: /eliminar/i }))
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(mockDelete).toHaveBeenCalledWith(
      '/catalog/movies/m1'
    )
  })
})
