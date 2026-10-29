import { describe, it, expect, beforeEach } from 'vitest'
import { useAuthStore } from '@/stores/authStore'

describe('authStore', () => {
  beforeEach(() => {
    useAuthStore.setState({ user: null, isAuthenticated: false })
  })

  it('estado inicial: no autenticado', () => {
    const { isAuthenticated, user } = useAuthStore.getState()
    expect(isAuthenticated).toBe(false)
    expect(user).toBeNull()
  })

  it('login establece user y marca autenticado', () => {
    useAuthStore.getState().login({ user: { id: 'u1', email: 'a@b.c', username: 'ana', role: 'user' } })
    const s = useAuthStore.getState()
    expect(s.isAuthenticated).toBe(true)
    expect(s.user?.email).toBe('a@b.c')
    expect(s.user?.role).toBe('user')
  })

  it('logout limpia user y desmarca autenticado', () => {
    useAuthStore.getState().login({ user: { id: 'u1', email: 'a@b.c', username: 'ana', role: 'user' } })
    useAuthStore.getState().logout()
    const s = useAuthStore.getState()
    expect(s.isAuthenticated).toBe(false)
    expect(s.user).toBeNull()
  })
})
