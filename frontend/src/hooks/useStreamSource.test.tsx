import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn() },
}))

import { apiClient } from '@/lib/api'
import { useStreamSource } from '@/hooks/useStreamSource'

const mockGet = vi.mocked(apiClient.get)

const TestComponent = ({ movieId }: { movieId: string }) => {
  const { data, isPending } = useStreamSource(movieId)
  if (isPending) return <div data-testid="pending">cargando</div>
  return <div data-testid="stream-url">{data?.stream_url ?? '-'}</div>
}

const wrapper = ({ children }: { children: React.ReactNode }) => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

describe('useStreamSource', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('llama a /player/stream/movie/{id} SIN user_id en la query', async () => {
    mockGet.mockResolvedValue({
      stream_url: '/api/v1/stream/movie/abc-123?token=xyz',
    })
    render(<TestComponent movieId="abc-123" />, { wrapper })
    await waitFor(() =>
      expect(screen.getByTestId('stream-url')).toHaveTextContent(
        '/api/v1/stream/movie/abc-123?token=xyz'
      )
    )
    expect(mockGet).toHaveBeenCalledTimes(1)
    const callArg = mockGet.mock.calls[0][0]
    expect(callArg).toBe('/player/stream/movie/abc-123')
    expect(callArg).not.toContain('user_id')
  })

  it('no llama al endpoint cuando no hay movieId', async () => {
    render(<TestComponent movieId="" />, { wrapper })
    expect(mockGet).not.toHaveBeenCalled()
  })

  it('no reutiliza la respuesta al volver: la posición habrá cambiado', async () => {
    mockGet.mockResolvedValue({ stream_url: '/s' })
    const client = new QueryClient()
    const view = render(
      <QueryClientProvider client={client}>
        <TestComponent movieId="abc" />
      </QueryClientProvider>
    )
    await waitFor(() => expect(screen.getByTestId('stream-url')).toHaveTextContent('/s'))

    view.unmount()

    await waitFor(() => expect(client.getQueryData(['stream', 'abc'])).toBeUndefined())
  })
})
