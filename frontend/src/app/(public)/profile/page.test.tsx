import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'

vi.mock('@/app/(public)/auth', () => ({
  requireAuth: vi.fn(),
}))

vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: vi.fn() }),
}))

import { requireAuth } from '@/app/(public)/auth'
import ProfilePage from '@/app/(public)/profile/page'

const mockUser = {
  id: 'u1',
  email: 'ana@ejemplo.com',
  username: 'ana',
  role: 'user',
  is_active: true,
  avatar_url: null,
  last_login: '2026-10-28T10:00:00Z',
  created_at: '2026-01-15T00:00:00Z',
}

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(requireAuth).mockResolvedValue(mockUser)
})

describe('ProfilePage', () => {
  it('encabeza la página con el título Mi Perfil', async () => {
    render(await ProfilePage())

    expect(
      screen.getByRole('heading', { level: 1, name: /mi perfil/i })
    ).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /ana/i })).toBeInTheDocument()
  })

  it('ofrece cerrar sesión como acción separada del contenido', async () => {
    render(await ProfilePage())

    expect(
      screen.getByRole('button', { name: /cerrar sesión/i })
    ).toBeInTheDocument()
  })
})