import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'

vi.mock('@/app/(public)/auth', () => ({
  requireAuth: vi.fn(),
}))

import { requireAuth } from '@/app/(public)/auth'
import SettingsPage from '@/app/(public)/settings/page'

const mockUser = {
  id: 'u1',
  email: 'ana@ejemplo.com',
  username: 'ana',
  role: 'user',
  is_active: true,
  avatar_url: null,
  last_login: null,
  created_at: null,
}

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(requireAuth).mockResolvedValue(mockUser)
  localStorage.clear()
})

afterEach(() => {
  localStorage.clear()
})

describe('SettingsPage', () => {
  it('muestra el título Configuración y el interruptor de idioma', async () => {
    render(await SettingsPage())

    expect(
      screen.getByRole('heading', { level: 1, name: /configuración/i })
    ).toBeInTheDocument()
    expect(
      screen.getByRole('switch', { name: /solo en español/i })
    ).toBeInTheDocument()
  })

  it('carga el estado del interruptor desde localStorage', async () => {
    localStorage.setItem('cine_only_spanish', '1')

    render(await SettingsPage())

    expect(screen.getByRole('switch', { name: /solo en español/i })).toBeChecked()
  })

  it('persiste el cambio en localStorage al marcar el interruptor', async () => {
    render(await SettingsPage())

    const toggle = screen.getByRole('switch', { name: /solo en español/i })
    expect(toggle).not.toBeChecked()

    fireEvent.click(toggle)

    expect(toggle).toBeChecked()
    expect(localStorage.getItem('cine_only_spanish')).toBe('1')
  })

  it('desmarcar el interruptor limpia el storage', async () => {
    localStorage.setItem('cine_only_spanish', '1')

    render(await SettingsPage())

    const toggle = screen.getByRole('switch', { name: /solo en español/i })
    expect(toggle).toBeChecked()

    fireEvent.click(toggle)

    expect(toggle).not.toBeChecked()
    expect(localStorage.getItem('cine_only_spanish')).toBeNull()
  })
})