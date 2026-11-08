import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import LogoutButton from '@/components/LogoutButton'

const replace = vi.fn()
const post = vi.fn()
const logoutStore = vi.fn()

vi.mock('@/lib/api', () => ({
  apiClient: {
    post: (...args: unknown[]) => post(...args),
  },
}))

vi.mock('next/navigation', () => ({
  useRouter: () => ({ replace }),
}))

vi.mock('@/stores/authStore', () => ({
  useAuthStore: Object.assign(() => ({ logout: logoutStore }), {
    getState: () => ({ logout: logoutStore }),
  }),
}))

beforeEach(() => {
  vi.clearAllMocks()
  post.mockResolvedValue(undefined)
  document.cookie = 'cine_csrf_token=csrf-123; path=/'
})

describe('LogoutButton', () => {
  it('revoca la sesion en el backend, limpia el store y va a /login', async () => {
    render(<LogoutButton />)

    fireEvent.click(screen.getByRole('button', { name: /cerrar sesión/i }))

    await waitFor(() => expect(replace).toHaveBeenCalledWith('/login'))
    expect(post).toHaveBeenCalledWith(
      '/users/auth/logout',
      {},
      expect.objectContaining({
        headers: expect.objectContaining({ 'X-CSRF-Token': 'csrf-123' }),
      })
    )
    expect(logoutStore).toHaveBeenCalled()
  })

  it('redirige a /login aunque el backend falle', async () => {
    post.mockRejectedValue(new Error('network'))

    render(<LogoutButton />)
    fireEvent.click(screen.getByRole('button', { name: /cerrar sesión/i }))

    await waitFor(() => expect(replace).toHaveBeenCalledWith('/login'))
    expect(logoutStore).toHaveBeenCalled()
  })
})
