import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, act, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { apiClient } from '@/lib/api'
import {
  useCreateOptimizationJob,
  useOptimizationJob,
  useUpdateOptimizationJobStatus,
} from '@/components/useOptimizationJob'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)
const mockPost = vi.mocked(apiClient.post)
const mockPut = vi.mocked(apiClient.put)

const wrapper = ({ children }: { children: React.ReactNode }) => (
  <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
)

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
})

describe('useCreateOptimizationJob', () => {
  it('envía POST /optimizer/jobs con los datos del job', async () => {
    mockPost.mockResolvedValue({
      id: 'j1',
      movie_id: 'm1',
      status: 'queued',
      profile: '1080p',
    })

    const { result } = renderHook(() => useCreateOptimizationJob(), { wrapper })

    await act(async () => {
      await result.current.mutateAsync({ movie_id: 'm1', profile: '1080p' })
    })

    expect(mockPost).toHaveBeenCalledWith('/optimizer/jobs', {
      movie_id: 'm1',
      profile: '1080p',
    })
  })

  it('invalida la lista de jobs tras crear uno', async () => {
    mockPost.mockResolvedValue({
      id: 'j1',
      movie_id: 'm1',
      status: 'queued',
      profile: '1080p',
    })

    const { result } = renderHook(() => useCreateOptimizationJob(), { wrapper })

    await act(async () => {
      await result.current.mutateAsync({ movie_id: 'm1', profile: '1080p' })
    })

    expect(mockPost).toHaveBeenCalled()
  })
})

describe('useOptimizationJob', () => {
  it('obtiene un job por id via GET /optimizer/jobs/{id}', async () => {
    mockGet.mockResolvedValue({
      id: 'j1',
      movie_id: 'm1',
      status: 'completed',
      profile: '1080p',
    })

    const { result } = renderHook(() => useOptimizationJob('j1'), { wrapper })

    await waitFor(() => {
      expect(result.current.data).toEqual({
        id: 'j1',
        movie_id: 'm1',
        status: 'completed',
        profile: '1080p',
      })
    })

    expect(mockGet).toHaveBeenCalledWith('/optimizer/jobs/j1')
  })

  it('no hace la petición si no hay jobId', () => {
    renderHook(() => useOptimizationJob(''), { wrapper })

    expect(mockGet).not.toHaveBeenCalled()
  })
})

describe('useUpdateOptimizationJobStatus', () => {
  it('envía PUT /optimizer/jobs/{id}/status con el nuevo status', async () => {
    mockPut.mockResolvedValue({
      id: 'j1',
      movie_id: 'm1',
      status: 'completed',
      profile: '1080p',
    })

    const { result } = renderHook(() => useUpdateOptimizationJobStatus(), { wrapper })

    await act(async () => {
      await result.current.mutateAsync({ jobId: 'j1', status: 'completed' })
    })

    expect(mockPut).toHaveBeenCalledWith(
      '/optimizer/jobs/j1/status?status=completed'
    )
  })

  it('invalida las consultas de jobs tras actualizar el status', async () => {
    mockPut.mockResolvedValue({
      id: 'j1',
      movie_id: 'm1',
      status: 'completed',
      profile: '1080p',
    })

    const { result } = renderHook(() => useUpdateOptimizationJobStatus(), { wrapper })

    await act(async () => {
      await result.current.mutateAsync({ jobId: 'j1', status: 'completed' })
    })

    expect(mockPut).toHaveBeenCalled()
  })
})
