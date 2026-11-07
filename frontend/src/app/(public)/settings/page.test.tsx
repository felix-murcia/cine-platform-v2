import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import SettingsPage from '@/app/(public)/settings/page'
import { useAuthStore } from '@/stores/authStore'

vi.mock('@/stores/authStore', () => ({
  useAuthStore: vi.fn(),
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
  last_login: null,
  created_at: null,
}

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(useAuthStore).mockImplementation((selector?: any) => {
    const state = { user: mockUser, isLoading: false, logout: vi.fn() }
    return selector ? selector(state) : state
  })
  localStorage.clear()
})

afterEach(() => {
  localStorage.clear()
})

describe('SettingsPage', () => {
  it('muestra el título Configuración y el interruptor de idioma', () => {
    render(<SettingsPage />)

    expect(
      screen.getByRole('heading', { level: 1, name: /configuración/i })
    ).toBeInTheDocument()
    expect(
      screen.getByRole('switch', { name: /solo en español/i })
    ).toBeInTheDocument()
  })

  it('carga el estado del interruptor desde localStorage', () => {
    localStorage.setItem('cine_only_spanish', '1')

    render(<SettingsPage />)

    expect(screen.getByRole('switch', { name: /solo en español/i })).toBeChecked()
  })

  it('persiste el cambio en localStorage al marcar el interruptor', () => {
    render(<SettingsPage />)

    const toggle = screen.getByRole('switch', { name: /solo en español/i })
    expect(toggle).not.toBeChecked()

    fireEvent.click(toggle)

    expect(toggle).toBeChecked()
    expect(localStorage.getItem('cine_only_spanish')).toBe('1')
  })

  it('desmarcar el interruptor limpia el storage', () => {
    localStorage.setItem('cine_only_spanish', '1')

    render(<SettingsPage />)

    const toggle = screen.getByRole('switch', { name: /solo en español/i })
    expect(toggle).toBeChecked()

    fireEvent.click(toggle)

    expect(toggle).not.toBeChecked()
    expect(localStorage.getItem('cine_only_spanish')).toBeNull()
  })
})