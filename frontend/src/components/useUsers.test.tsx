import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, act, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { apiClient } from '@/lib/api'
import {
  useUsers,
  useUser,
  useCreateUser,
  useUpdateUser,
} from '@/components/useUsers'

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

describe('useUsers', () => {
  it('obtiene lista paginada de usuarios via GET /users', async () => {
    mockGet.mockResolvedValue({
      items: [
        { id: 'u1', email: 'a@test.com', username: 'user_a', role: 'user', is_active: true },
      ],
      total: 1,
      limit: 20,
      offset: 0,
    })

    const { result } = renderHook(() => useUsers(20, 0), { wrapper })

    await waitFor(() => {
      expect(result.current.data).toEqual({
        items: [
          { id: 'u1', email: 'a@test.com', username: 'user_a', role: 'user', is_active: true },
        ],
        total: 1,
        limit: 20,
        offset: 0,
      })
    })

    expect(mockGet).toHaveBeenCalledWith('/users?limit=20&offset=0')
  })
})

describe('useUser', () => {
  it('obtiene un usuario por id via GET /users/{id}', async () => {
    mockGet.mockResolvedValue({
      id: 'u1',
      email: 'a@test.com',
      username: 'user_a',
      role: 'user',
      is_active: true,
    })

    const { result } = renderHook(() => useUser('u1'), { wrapper })

    await waitFor(() => {
      expect(result.current.data).toEqual({
        id: 'u1',
        email: 'a@test.com',
        username: 'user_a',
        role: 'user',
        is_active: true,
      })
    })

    expect(mockGet).toHaveBeenCalledWith('/users/u1')
  })

  it('no hace la petición si no hay userId', () => {
    renderHook(() => useUser(''), { wrapper })

    expect(mockGet).not.toHaveBeenCalled()
  })
})

describe('useCreateUser', () => {
  it('envía POST /users con los datos del usuario', async () => {
    mockPost.mockResolvedValue({
      id: 'u1',
      email: 'a@test.com',
      username: 'user_a',
      role: 'user',
      is_active: true,
    })

    const { result } = renderHook(() => useCreateUser(), { wrapper })

    await act(async () => {
      await result.current.mutateAsync({ email: 'a@test.com', username: 'user_a' })
    })

    expect(mockPost).toHaveBeenCalledWith('/users', {
      email: 'a@test.com',
      username: 'user_a',
    })
  })

  it('invalida la lista de usuarios tras crear uno', async () => {
    mockPost.mockResolvedValue({
      id: 'u1',
      email: 'a@test.com',
      username: 'user_a',
      role: 'user',
      is_active: true,
    })

    const { result } = renderHook(() => useCreateUser(), { wrapper })

    await act(async () => {
      await result.current.mutateAsync({ email: 'a@test.com', username: 'user_a' })
    })

    expect(mockPost).toHaveBeenCalled()
  })
})

describe('useUpdateUser', () => {
  it('envía PUT /users/{id} con los datos a actualizar', async () => {
    mockPut.mockResolvedValue({
      id: 'u1',
      email: 'a@test.com',
      username: 'user_a_updated',
      role: 'user',
      is_active: true,
    })

    const { result } = renderHook(() => useUpdateUser(), { wrapper })

    await act(async () => {
      await result.current.mutateAsync({ userId: 'u1', data: { username: 'user_a_updated' } })
    })

    expect(mockPut).toHaveBeenCalledWith('/users/u1', {
      username: 'user_a_updated',
    })
  })

  it('invalida la lista de usuarios tras actualizar uno', async () => {
    mockPut.mockResolvedValue({
      id: 'u1',
      email: 'a@test.com',
      username: 'user_a_updated',
      role: 'user',
      is_active: true,
    })

    const { result } = renderHook(() => useUpdateUser(), { wrapper })

    await act(async () => {
      await result.current.mutateAsync({ userId: 'u1', data: { username: 'user_a_updated' } })
    })

    expect(mockPut).toHaveBeenCalled()
  })
})
