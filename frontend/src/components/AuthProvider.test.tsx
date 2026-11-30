import { describe, it, expect, beforeEach, vi } from 'vitest'
import { render } from '@testing-library/react'
import { AuthProvider } from '@/components/AuthProvider'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn() },
}))

const navegacion = vi.hoisted(() => ({ ruta: '/catalog' }))
vi.mock('next/navigation', () => ({ usePathname: () => navegacion.ruta }))

const mockGet = vi.mocked(apiClient.get)
const replace = vi.fn()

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
    replace.mockReset()
    navegacion.ruta = '/catalog'
    vi.stubGlobal('location', { replace })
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

  it('vuelve a comprobar la sesion al cambiar de pantalla (123)', async () => {
    mockGet.mockResolvedValue(userFixture)
    const arbol = (
      <AuthProvider>
        <span>hijo</span>
      </AuthProvider>
    )
    const { rerender } = render(arbol)
    await vi.waitFor(() => expect(useAuthStore.getState().user).toEqual(userFixture))

    navegacion.ruta = '/movies/1'
    rerender(
      <AuthProvider>
        <span>otra</span>
      </AuthProvider>,
    )

    await vi.waitFor(() => expect(mockGet).toHaveBeenCalledTimes(2))
  })

  it('sin sesion lleva al login (123)', async () => {
    useAuthStore.setState({ user: userFixture, isAuthenticated: true })
    mockGet.mockRejectedValue(new Error('API error 401: {}'))

    render(
      <AuthProvider>
        <span>hijo</span>
      </AuthProvider>,
    )

    await vi.waitFor(() => expect(replace).toHaveBeenCalledWith('/login'))
    expect(useAuthStore.getState().user).toBeNull()
  })

  it('un fallo del servidor no cierra la sesion (123)', async () => {
    useAuthStore.setState({ user: userFixture, isAuthenticated: true })
    mockGet.mockRejectedValue(new Error('API error 502: '))

    render(
      <AuthProvider>
        <span>hijo</span>
      </AuthProvider>,
    )

    await vi.waitFor(() => expect(useAuthStore.getState().isLoading).toBe(false))
    expect(replace).not.toHaveBeenCalled()
    expect(useAuthStore.getState().user).toEqual(userFixture)
  })

  it('deja el store vacio cuando /users/auth/me falla (sin sesion)', async () => {
    mockGet.mockRejectedValue(new Error('API error 401: {}'))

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
