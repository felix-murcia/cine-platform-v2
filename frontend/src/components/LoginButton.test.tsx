import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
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

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(useAuthStore).mockImplementation((selector?: any) => {
    const state = { login: mockLogin, user: null, token: null, isAuthenticated: false }
    return selector ? selector(state) : state
  })
  mockPost.mockResolvedValue({
    access_token: 'backend-token',
    user: { id: 'u1', email: 'a@b.c', username: 'ana', role: 'user' },
  })
})

afterEach(() => {
  vi.restoreAllMocks()
  delete (window as any).google
})

describe('LoginButton', () => {
  it('renderiza botón de inicio de sesión con Google', () => {
    render(<LoginButton />)
    expect(
      screen.getByRole('button', { name: /iniciar sesi[oó]n con google/i })
    ).toBeInTheDocument()
  })

  it('llama al login del store con token y user del backend', async () => {
    let googleCallback: ((credential: string) => void) | null = null
    ;(window as any).google = {
      accounts: {
        id: {
          initialize: vi.fn((config: { callback: (credential: string) => void }) => {
            googleCallback = config.callback
          }),
          prompt: vi.fn(() => {
            googleCallback?.('fake-id-token')
          }),
        },
      },
    }

    render(<LoginButton />)
    await new Promise((resolve) => setTimeout(resolve, 0))
    // Invoca directamente el callback de Google (simula respuesta de Google)
    googleCallback?.('fake-id-token')
    await new Promise((resolve) => setTimeout(resolve, 100))

    expect(mockPost).toHaveBeenCalledTimes(1)
    expect(mockLogin).toHaveBeenCalledWith(
      expect.objectContaining({ token: 'backend-token', user: expect.objectContaining({ email: 'a@b.c' }) })
    )
  })
})
