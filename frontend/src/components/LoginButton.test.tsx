import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { LoginButton } from '@/components/LoginButton'
import { useAuthStore } from '@/stores/authStore'

vi.mock('@/stores/authStore', () => ({
  useAuthStore: vi.fn(),
}))
vi.mock('@/lib/api', () => ({
  apiClient: {
    post: vi.fn(),
  },
}))

import { apiClient } from '@/lib/api'

const mockLogin = vi.fn()
const mockPost = vi.mocked(apiClient.post)
let mockHref = ''

beforeEach(() => {
  vi.clearAllMocks()
  sessionStorage.clear()
  mockHref = ''
  // Mock de window.location: capturar asignaciones a href (sin navegar de verdad)
  Object.defineProperty(window, 'location', {
    value: {
      get href() { return mockHref },
      set href(v) { mockHref = v },
    },
    configurable: true,
  })

  vi.mocked(useAuthStore).mockImplementation((selector?: any) => {
    const state = { login: mockLogin, user: null, token: null, isAuthenticated: false }
    return selector ? selector(state) : state
  })
  mockPost.mockResolvedValue({
    authorization_url: 'http://oauth2:8000/authorize?code_challenge=xyz&state=abc',
    code_verifier: 'verifier-123',
    state: 'abc',
  })
})

afterEach(() => {
  vi.restoreAllMocks()
  sessionStorage.clear()
})

describe('LoginButton (OAuth2 PKCE)', () => {
  it('renderiza botón de inicio de sesión (sin referencia a Google)', () => {
    render(<LoginButton />)
    expect(
      screen.getByRole('button', { name: /iniciar sesión/i })
    ).toBeInTheDocument()
  })

  it('no muestra texto de Google', () => {
    render(<LoginButton />)
    expect(
      screen.queryByText(/google/i)
    ).not.toBeInTheDocument()
  })

  it('llama a login-url, guarda verifier/state en sessionStorage y redirige', async () => {
    render(<LoginButton />)
    await fireEvent.click(screen.getByRole('button', { name: /iniciar sesión/i }))

    expect(mockPost).toHaveBeenCalledTimes(1)
    expect(mockPost).toHaveBeenCalledWith('/users/auth/login-url')

    // Debe persistir verifier y state antes de redirigir
    await waitFor(() => {
      expect(sessionStorage.getItem('cine_pkce_verifier')).toBe('verifier-123')
      expect(sessionStorage.getItem('cine_oauth_state')).toBe('abc')
    })

    // Redirige a la URL de autorización del servidor OAuth2
    expect(mockHref).toBe('http://oauth2:8000/authorize?code_challenge=xyz&state=abc')
  })
})
