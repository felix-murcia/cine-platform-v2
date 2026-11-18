import { describe, it, expect, beforeEach, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { AdminGuard } from '@/components/AdminGuard'
import { useAuthStore } from '@/stores/authStore'

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
  }),
}))

describe('AdminGuard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    useAuthStore.setState({ user: null, isAuthenticated: false, isLoading: false })
  })

  it('renderiza hijos cuando el rol es admin', () => {
    useAuthStore.setState({
      user: { id: 'u1', email: 'a@b.c', username: 'admin', role: 'admin' },
      isAuthenticated: true,
      isLoading: false,
    })

    render(
      <AdminGuard>
        <div data-testid="admin-content">Panel Admin</div>
      </AdminGuard>
    )

    expect(screen.getByTestId('admin-content')).toBeInTheDocument()
  })

  it('no renderiza hijos cuando el rol es user', () => {
    useAuthStore.setState({
      user: { id: 'u1', email: 'a@b.c', username: 'user', role: 'user' },
      isAuthenticated: true,
      isLoading: false,
    })

    render(
      <AdminGuard>
        <div data-testid="admin-content">Panel Admin</div>
      </AdminGuard>
    )

    expect(screen.queryByTestId('admin-content')).not.toBeInTheDocument()
  })

  it('no renderiza hijos cuando no hay usuario autenticado', () => {
    useAuthStore.setState({
      user: null,
      isAuthenticated: false,
      isLoading: false,
    })

    render(
      <AdminGuard>
        <div data-testid="admin-content">Panel Admin</div>
      </AdminGuard>
    )

    expect(screen.queryByTestId('admin-content')).not.toBeInTheDocument()
  })

  it('muestra loading mientras isLoading es true', () => {
    useAuthStore.setState({
      user: null,
      isAuthenticated: false,
      isLoading: true,
    })

    const { container } = render(
      <AdminGuard>
        <div data-testid="admin-content">Panel Admin</div>
      </AdminGuard>
    )

    // Verificar que hay un spinner (div con animate-spin)
    const spinner = container.querySelector('.animate-spin')
    expect(spinner).toBeInTheDocument()
  })
})