import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { OptimizationJobList } from '@/components/OptimizationJobList'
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

describe('OptimizationJobList', () => {
  it('renderiza lista de trabajos de optimización', async () => {
    mockGet.mockResolvedValue([
      { id: 'j1', movie_id: 'm1', status: 'completed', profile: '1080p', created_at: '2024-01-01T00:00:00Z' },
      { id: 'j2', movie_id: 'm2', status: 'queued', profile: '720p', created_at: '2024-01-02T00:00:00Z' },
    ] as any)

    renderWithQueryClient(<OptimizationJobList />)

    await waitFor(() => {
      expect(screen.getByText('j1')).toBeInTheDocument()
      expect(screen.getByText('j2')).toBeInTheDocument()
      expect(screen.getByText(/completed/i)).toBeInTheDocument()
      expect(screen.getByText(/queued/i)).toBeInTheDocument()
    })

    expect(mockGet).toHaveBeenCalledWith('/optimizer/jobs')
  })

  it('muestra estado vacío cuando no hay trabajos', async () => {
    mockGet.mockResolvedValue([] as any)

    renderWithQueryClient(<OptimizationJobList />)

    await waitFor(() => {
      expect(screen.getByText(/no hay trabajos de optimización/i)).toBeInTheDocument()
    })
  })
})
