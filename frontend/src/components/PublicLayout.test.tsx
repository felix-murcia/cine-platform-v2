import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import PublicLayout from '@/components/PublicLayout'
import { useAuthStore } from '@/stores/authStore'

vi.mock('@/stores/authStore', () => ({
  useAuthStore: Object.assign(vi.fn(), {
    getState: () => ({ logout: vi.fn() }),
  }),
}))

vi.mock('@/lib/api', () => ({
  apiClient: {
    post: vi.fn(),
  },
}))

vi.mock('next/navigation', () => ({
  useRouter: () => ({ replace: vi.fn() }),
}))

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(useAuthStore).mockImplementation((selector?: any) => {
    const state = { user: null, logout: vi.fn(), isLoading: false }
    return selector ? selector(state) : state
  })
})

describe('PublicLayout (menú móvil y colapsable)', () => {
  it('renderiza el sidebar colapsado por defecto', () => {
    render(
      <PublicLayout>
        <p>contenido</p>
      </PublicLayout>
    )

    const sidebar = screen.getByRole('complementary')
    expect(sidebar).toHaveClass('collapsed')
  })

  it('abre el menú lateral al pulsar el botón hamburguesa', () => {
    render(
      <PublicLayout>
        <p>contenido</p>
      </PublicLayout>
    )

    const toggle = screen.getByRole('button', { name: 'Abrir menú' })
    expect(toggle).toHaveAttribute('aria-expanded', 'false')

    fireEvent.click(toggle)

    const sidebar = screen.getByRole('complementary')
    expect(sidebar).toHaveClass('open')
    expect(screen.getByRole('button', { name: 'Cerrar menú' })).toHaveAttribute(
      'aria-expanded',
      'true'
    )
  })

  it('cierra el menú al pulsar el overlay', () => {
    render(
      <PublicLayout>
        <p>contenido</p>
      </PublicLayout>
    )

    fireEvent.click(screen.getByRole('button', { name: 'Abrir menú' }))
    expect(screen.getByRole('complementary')).toHaveClass('open')

    fireEvent.click(screen.getByTestId('menu-overlay'))

    expect(screen.getByRole('complementary')).not.toHaveClass('open')
    expect(screen.getByRole('button', { name: 'Abrir menú' })).toHaveAttribute(
      'aria-expanded',
      'false'
    )
  })

  it('muestra el botón de login en la parte inferior del sidebar', () => {
    render(
      <PublicLayout>
        <p>contenido</p>
      </PublicLayout>
    )

    const loginLink = screen.getByRole('link', { name: 'Iniciar Sesión' })
    expect(loginLink).toBeInTheDocument()
    // Should be at the bottom (mt-auto)
    expect(loginLink.closest('.menu-logout-wrapper')).toHaveClass('mt-auto')
  })

  it('muestra el botón de logout cuando el usuario está autenticado', () => {
    vi.mocked(useAuthStore).mockImplementation((selector?: any) => {
      const state = {
        user: { email: 'test@test.com', role: 'user' },
        logout: vi.fn(),
        isLoading: false
      }
      return selector ? selector(state) : state
    })

    render(
      <PublicLayout>
        <p>contenido</p>
      </PublicLayout>
    )

    const logoutBtn = screen.getByRole('button', { name: 'Cerrar Sesión' })
    expect(logoutBtn).toBeInTheDocument()
    expect(logoutBtn.closest('.menu-logout-wrapper')).toHaveClass('mt-auto')
  })
})