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

describe('PublicLayout (menú móvil)', () => {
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
})
