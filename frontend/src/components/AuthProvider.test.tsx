import { describe, it, expect, beforeEach, vi } from 'vitest'
import { render } from '@testing-library/react'
import { AuthProvider } from '@/components/AuthProvider'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn() },
}))

const mockGet = vi.mocked(apiClient.get)

const userFixture = {
  id: 'u1',
  email: 'ana@ejemplo.com',
  username: 'ana',
  role: 'user',
  avatar_url: '/avatar.jpg',
}

describe('AuthProvider - rehidratacion de sesion', () => {
  beforeEach(() => {
    useAuthStore.setState({ user: null, isAuthenticated: false })
    mockGet.mockReset()
  })

  it('llamada a GET /users/auth/me al montar si no hay usuario en el store', async () => {
    mockGet.mockResolvedValue(userFixture)

    render(
      <AuthProvider>
        <span data-testid="hijo">hijo</span>
      </AuthProvider>,
    )

    expect(mockGet).toHaveBeenCalledWith('/users/auth/me')
  })

  it('rehidrata el store con el usuario devuelto por /users/auth/me', async () => {
    mockGet.mockResolvedValue(userFixture)

    render(
      <AuthProvider>
        <span data-testid="hijo">hijo</span>
      </AuthProvider>,
    )

    await vi.waitFor(() => {
      const state = useAuthStore.getState()
      expect(state.user).toEqual(userFixture)
      expect(state.isAuthenticated).toBe(true)
    })
  })

  it('no llama a /users/auth/me si ya hay usuario en el store', () => {
    useAuthStore.setState({
      user: userFixture,
      isAuthenticated: true,
    })

    render(
      <AuthProvider>
        <span data-testid="hijo">hijo</span>
      </AuthProvider>,
    )

    expect(mockGet).not.toHaveBeenCalled()
  })

  it('deja el store vacio cuando /users/auth/me falla (sin sesion)', async () => {
    mockGet.mockRejectedValue(new Error('401'))

    render(
      <AuthProvider>
        <span data-testid="hijo">hijo</span>
      </AuthProvider>,
    )

    await vi.waitFor(() => {
      const state = useAuthStore.getState()
      expect(state.user).toBeNull()
      expect(state.isAuthenticated).toBe(false)
    })
  })
})
