import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ProfileCard } from '@/components/ProfileCard'

describe('ProfileCard', () => {
  const baseUser = {
    id: 'u1',
    email: 'ana@ejemplo.com',
    username: 'ana',
    role: 'user',
    avatar_url: '/avatar.jpg',
    last_login: '2026-10-28T10:00:00Z',
    created_at: '2026-01-15T00:00:00Z',
  }

  it('renderiza datos del usuario', () => {
    render(<ProfileCard user={baseUser} />)

    expect(screen.getByText('ana')).toBeInTheDocument()
    expect(screen.getByText('ana@ejemplo.com')).toBeInTheDocument()
    expect(screen.getByText(/rol: user/i)).toBeInTheDocument()
  })

  it('muestra rol admin con badge distintivo', () => {
    const user = {
      ...baseUser,
      id: 'u2',
      email: 'admin@ejemplo.com',
      username: 'admin',
      avatar_url: null,
      role: 'admin',
    }

    render(<ProfileCard user={user} />)

    expect(screen.getByText(/rol: admin/i)).toBeInTheDocument()
  })

  it('renderiza sin avatar cuando no hay avatar_url', () => {
    const user = {
      ...baseUser,
      id: 'u3',
      email: 'sinavatar@ejemplo.com',
      username: 'sinavatar',
      avatar_url: null,
    }

    render(<ProfileCard user={user} />)

    expect(screen.getByText('sinavatar')).toBeInTheDocument()
  })

  it('muestra seccion de sesion actual con estado y ultimo acceso', () => {
    render(<ProfileCard user={baseUser} />)

    expect(screen.getByText(/estado de la sesión/i)).toBeInTheDocument()
    expect(screen.getByText(/activa/i)).toBeInTheDocument()
    expect(screen.getByText(/último acceso/i)).toBeInTheDocument()
    expect(screen.getByText(/rol de sesión/i)).toBeInTheDocument()
  })

  it('agrupa los datos en secciones con título propio', () => {
    render(<ProfileCard user={baseUser} />)

    expect(
      screen.getByRole('heading', { name: /información de la cuenta/i })
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: /estado de la sesión/i })
    ).toBeInTheDocument()
  })

  it('muestra guion cuando no hay ultimo acceso', () => {
    const user = {
      ...baseUser,
      id: 'u4',
      last_login: null,
    }

    render(<ProfileCard user={user} />)

    expect(screen.getByText('—')).toBeInTheDocument()
  })
})
