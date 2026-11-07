import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import ProfilePage from '@/app/(public)/profile/page'
import { useAuthStore } from '@/stores/authStore'

vi.mock('@/stores/authStore', () => ({
  useAuthStore: vi.fn(),
}))

vi.mock('@/lib/api', () => ({
  apiClient: { post: vi.fn() },
}))

vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: vi.fn() }),
}))

const mockUser = {
  id: 'u1',
  email: 'ana@ejemplo.com',
  username: 'ana',
  role: 'user',
  avatar_url: null,
  last_login: '2026-10-28T10:00:00Z',
  created_at: '2026-01-15T00:00:00Z',
}

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(useAuthStore).mockImplementation((selector?: any) => {
    const state = { user: mockUser, isLoading: false, logout: vi.fn() }
    return selector ? selector(state) : state
  })
})

describe('ProfilePage', () => {
  it('encabeza la página con el título Mi Perfil', () => {
    render(<ProfilePage />)

    expect(
      screen.getByRole('heading', { level: 1, name: /mi perfil/i })
    ).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /ana/i })).toBeInTheDocument()
  })

  it('ofrece cerrar sesión como acción separada del contenido', () => {
    render(<ProfilePage />)

    expect(
      screen.getByRole('button', { name: /cerrar sesión/i })
    ).toBeInTheDocument()
  })
})
