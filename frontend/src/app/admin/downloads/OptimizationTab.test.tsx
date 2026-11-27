import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { OptimizationTab } from './OptimizationTab'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
}))

const mockGet = vi.mocked(apiClient.get)

function renderOptimization() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <OptimizationTab />
    </QueryClientProvider>,
  )
}

afterEach(() => {
  vi.clearAllMocks()
})

describe('OptimizationTab (pestaña Optimización)', () => {
  beforeEach(() => {
    mockGet.mockImplementation((path: string) => {
      if (path === '/optimizer/profiles') {
        return Promise.resolve([
          { id: 'balanced', name: 'Balanceado', description: 'd', parameters: {} },
        ])
      }
      if (path === '/optimizer/optimize-torrent/active') {
        return Promise.resolve([])
      }
      if (path === '/optimization-history/latest') {
        return Promise.resolve([])
      }
      return Promise.resolve([])
    })
  })

  it('llama a GET /optimizer/profiles, /optimizer/optimize-torrent/active y /optimization-history/latest', async () => {
    renderOptimization()
    await (new Promise((r) => setTimeout(r, 50)) as unknown as void)
    expect(
      mockGet.mock.calls.some(([p]) => String(p) === '/optimizer/profiles')
    ).toBe(true)
    expect(
      mockGet.mock.calls.some(
        ([p]) => String(p) === '/optimizer/optimize-torrent/active'
      )
    ).toBe(true)
    expect(
      mockGet.mock.calls.some(([p]) => String(p) === '/optimization-history/latest')
    ).toBe(true)
  })

  it('muestra selector de perfiles con los perfiles devueltos', async () => {
    renderOptimization()
    await waitFor(() => expect(screen.getByText('Balanceado')).toBeInTheDocument())
  })

  it('muestra lista de optimizaciones activas con progreso', async () => {
    mockGet.mockImplementation((path: string) => {
      if (path === '/optimizer/profiles') return Promise.resolve([])
      if (path === '/optimizer/optimize-torrent/active') {
        return Promise.resolve([
          { id: 'j1', status: 'queued', progress: 30, profile: 'balanced', movie_id: 'm1' },
        ])
      }
      if (path === '/optimization-history/latest') return Promise.resolve([])
      return Promise.resolve([])
    })
    renderOptimization()
    await waitFor(() => {
      expect(screen.getByText('j1')).toBeInTheDocument()
      expect(screen.getByText('30%')).toBeInTheDocument()
    })
  })

  it('muestra historial reciente de optimizaciones', async () => {
    mockGet.mockImplementation((path: string) => {
      if (path === '/optimizer/profiles') return Promise.resolve([])
      if (path === '/optimizer/optimize-torrent/active') return Promise.resolve([])
      if (path === '/optimization-history/latest') {
        return Promise.resolve([
          { id: 'h1', movie_id: 'm1', status: 'completed', profile: 'high_quality', progress: 100 },
        ])
      }
      return Promise.resolve([])
    })
    renderOptimization()
    await waitFor(() => {
      expect(screen.getByText('h1')).toBeInTheDocument()
      expect(screen.getByText('m1')).toBeInTheDocument()
    })
  })
})
