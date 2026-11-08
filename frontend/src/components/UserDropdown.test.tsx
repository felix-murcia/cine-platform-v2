import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import UserDropdown from '@/components/UserDropdown'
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

const mockUser = {
  username: 'felix',
  email: 'felix@example.com',
  avatar_url: null,
  role: 'user',
}

function mockAuth(user: typeof mockUser | null, isLoading = false) {
  vi.mocked(useAuthStore).mockImplementation((selector?: any) => {
    const state = { user, logout: vi.fn(), isLoading }
    return selector ? selector(state) : state
  })
}

beforeEach(() => {
  vi.clearAllMocks()
  mockAuth(mockUser)
})

describe('UserDropdown', () => {
  it('despliega el menú de usuario al pulsar el botón', () => {
    render(<UserDropdown />)

    const trigger = screen.getByRole('button', { name: /felix/i })
    expect(trigger).toHaveAttribute('aria-expanded', 'false')

    fireEvent.click(trigger)

    expect(trigger).toHaveAttribute('aria-expanded', 'true')
    const menu = screen.getByRole('menu')
    expect(menu).toHaveClass('dropdown-menu')
    expect(menu).toHaveClass('show')
    expect(screen.getByRole('menuitem', { name: /mi perfil/i })).toBeInTheDocument()
  })

  it('cierra el menú al pulsar fuera', () => {
    render(<UserDropdown />)

    const trigger = screen.getByRole('button', { name: /felix/i })
    fireEvent.click(trigger)
    expect(trigger).toHaveAttribute('aria-expanded', 'true')

    fireEvent.mouseDown(document.body)

    expect(trigger).toHaveAttribute('aria-expanded', 'false')
    expect(screen.getByRole('menu')).not.toHaveClass('show')
  })

  it('cierra el menú con la tecla Escape', () => {
    render(<UserDropdown />)

    const trigger = screen.getByRole('button', { name: /felix/i })
    fireEvent.click(trigger)

    fireEvent.keyDown(document, { key: 'Escape' })

    expect(trigger).toHaveAttribute('aria-expanded', 'false')
  })

  it('muestra enlace de inicio de sesión cuando no hay usuario', () => {
    mockAuth(null)

    render(<UserDropdown />)

    expect(screen.getByRole('link', { name: /iniciar sesión/i })).toBeInTheDocument()
    expect(screen.queryByRole('menu')).not.toBeInTheDocument()
  })
})
