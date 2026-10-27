import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { CommentList } from '@/components/CommentList'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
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

describe('CommentList', () => {
  it('renderiza lista de comentarios de una película', async () => {
    mockGet.mockResolvedValue({
      items: [
        { id: 'c1', user_id: 'u1', username: 'ana', movie_id: 'm1', movie_title: 'Matrix', text: 'Gran película', created_at: '2024-01-01T00:00:00Z' },
        { id: 'c2', user_id: 'u2', username: 'luis', movie_id: 'm1', movie_title: 'Matrix', text: 'Me gustó mucho', created_at: '2024-01-02T00:00:00Z' },
      ],
      total: 2,
      limit: 20,
      offset: 0,
    } as any)

    renderWithQueryClient(<CommentList movieId="m1" />)

    await waitFor(() => {
      expect(screen.getByText('ana')).toBeInTheDocument()
      expect(screen.getByText('luis')).toBeInTheDocument()
      expect(screen.getByText('Gran película')).toBeInTheDocument()
      expect(screen.getByText('Me gustó mucho')).toBeInTheDocument()
    })

    expect(mockGet).toHaveBeenCalledWith(
      expect.stringContaining('/comments/movie/m1')
    )
  })

  it('muestra estado vacío cuando no hay comentarios', async () => {
    mockGet.mockResolvedValue({
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
    } as any)

    renderWithQueryClient(<CommentList movieId="m1" />)

    await waitFor(() => {
      expect(screen.getByText(/no hay comentarios/i)).toBeInTheDocument()
    })
  })
})
