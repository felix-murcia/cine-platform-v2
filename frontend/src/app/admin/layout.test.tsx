import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { useAuthStore } from '@/stores/authStore'
import AdminLayoutWrapper from './layout'

vi.mock('./auth', () => ({
  requireAdminAuth: vi.fn().mockResolvedValue({
    id: 'admin-1',
    email: 'admin@cine.test',
    username: 'admin',
    role: 'admin',
    is_active: true,
  }),
}))

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn().mockResolvedValue({
      id: 'admin-1',
      email: 'admin@cine.test',
      username: 'admin',
      role: 'admin',
    }),
  },
}))

vi.mock('next/navigation', () => ({
  useRouter: () => ({ replace: vi.fn(), push: vi.fn(), prefetch: vi.fn() }),
  usePathname: () => '/admin',
}))

beforeEach(() => {
  useAuthStore.setState({
    user: null,
    isAuthenticated: false,
    isLoading: true,
  })
})

describe('AdminLayoutWrapper', () => {
  it('deja de mostrar "Cargando..." y renderiza el contenido del panel', async () => {
    const ui = await AdminLayoutWrapper({
      children: <div data-testid="admin-content">contenido admin</div>,
    })

    render(ui)

    expect(await screen.findByTestId('admin-content')).toBeInTheDocument()
    expect(screen.queryByText('Cargando...')).not.toBeInTheDocument()
  })
})
