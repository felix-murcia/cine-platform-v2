import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import OptimizePage from './page'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <OptimizePage />
    </QueryClientProvider>,
  )
}

describe('Admin /optimize', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGet.mockResolvedValue([])
  })

  it('consume el endpoint real de trabajos de optimización', async () => {
    renderPage()

    expect(
      await screen.findByText('No hay trabajos de optimización'),
    ).toBeInTheDocument()
    expect(mockGet).toHaveBeenCalledWith('/optimizer/jobs')
  })

  it('no simula una subida ni un progreso falsos', async () => {
    renderPage()

    await screen.findByText('No hay trabajos de optimización')

    expect(screen.queryByText(/subiendo/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/procesando/i)).not.toBeInTheDocument()
    expect(screen.queryByText('Selecciona un perfil')).not.toBeInTheDocument()
  })
})
