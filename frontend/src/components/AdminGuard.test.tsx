import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { AdminGuard } from '@/components/AdminGuard'

const mockUseAuthStore = vi.hoisted(() => {
  const m = vi.fn()
  m.getState = vi.fn()
  return m
})

vi.mock('@/stores/authStore', () => ({
  useAuthStore: mockUseAuthStore,
}))

describe('AdminGuard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renderiza hijos cuando el rol es admin', () => {
    mockUseAuthStore.getState.mockReturnValue({
      user: { id: 'u1', email: 'a@b.c', username: 'admin', role: 'admin' },
      token: 'tok',
      isAuthenticated: true,
    })

    render(
      <AdminGuard>
        <div data-testid="admin-content">Panel Admin</div>
      </AdminGuard>
    )

    expect(screen.getByTestId('admin-content')).toBeInTheDocument()
  })

  it('no renderiza hijos cuando el rol es user', () => {
    mockUseAuthStore.getState.mockReturnValue({
      user: { id: 'u1', email: 'a@b.c', username: 'user', role: 'user' },
      token: 'tok',
      isAuthenticated: true,
    })

    render(
      <AdminGuard>
        <div data-testid="admin-content">Panel Admin</div>
      </AdminGuard>
    )

    expect(screen.queryByTestId('admin-content')).not.toBeInTheDocument()
  })

  it('no renderiza hijos cuando no hay usuario autenticado', () => {
    mockUseAuthStore.getState.mockReturnValue({
      user: null,
      token: null,
      isAuthenticated: false,
    })

    render(
      <AdminGuard>
        <div data-testid="admin-content">Panel Admin</div>
      </AdminGuard>
    )

    expect(screen.queryByTestId('admin-content')).not.toBeInTheDocument()
  })
})
