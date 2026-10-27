import { describe, it, expect, beforeEach } from 'vitest'
import { useAuthStore } from '@/stores/authStore'

describe('authStore', () => {
  beforeEach(() => {
    useAuthStore.setState({ user: null, token: null })
  })

  it('estado inicial: no autenticado', () => {
    const { isAuthenticated, user, token } = useAuthStore.getState()
    expect(isAuthenticated).toBe(false)
    expect(user).toBeNull()
    expect(token).toBeNull()
  })

  it('login establece token y user', () => {
    useAuthStore.getState().login({ token: 'tok-123', user: { id: 'u1', email: 'a@b.c', username: 'ana', role: 'user' } })
    const s = useAuthStore.getState()
    expect(s.isAuthenticated).toBe(true)
    expect(s.token).toBe('tok-123')
    expect(s.user?.email).toBe('a@b.c')
    expect(s.user?.role).toBe('user')
  })

  it('logout limpia token y user', () => {
    useAuthStore.getState().login('tok-123', { id: 'u1', email: 'a@b.c', username: 'ana', role: 'user' })
    useAuthStore.getState().logout()
    const s = useAuthStore.getState()
    expect(s.isAuthenticated).toBe(false)
    expect(s.token).toBeNull()
    expect(s.user).toBeNull()
  })
})
