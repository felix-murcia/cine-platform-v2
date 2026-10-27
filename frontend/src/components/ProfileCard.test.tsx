import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ProfileCard } from '@/components/ProfileCard'

describe('ProfileCard', () => {
  it('renderiza datos del usuario', () => {
    const user = {
      id: 'u1',
      email: 'ana@ejemplo.com',
      username: 'ana',
      role: 'user',
      avatar_url: '/avatar.jpg',
    }

    render(<ProfileCard user={user} />)

    expect(screen.getByText('ana')).toBeInTheDocument()
    expect(screen.getByText('ana@ejemplo.com')).toBeInTheDocument()
    expect(screen.getByText(/rol: user/i)).toBeInTheDocument()
  })

  it('muestra rol admin con badge distintivo', () => {
    const user = {
      id: 'u2',
      email: 'admin@ejemplo.com',
      username: 'admin',
      role: 'admin',
      avatar_url: null,
    }

    render(<ProfileCard user={user} />)

    expect(screen.getByText(/rol: admin/i)).toBeInTheDocument()
  })

  it('renderiza sin avatar cuando no hay avatar_url', () => {
    const user = {
      id: 'u3',
      email: 'sinavatar@ejemplo.com',
      username: 'sinavatar',
      role: 'user',
      avatar_url: null,
    }

    render(<ProfileCard user={user} />)

    expect(screen.getByText('sinavatar')).toBeInTheDocument()
  })
})
