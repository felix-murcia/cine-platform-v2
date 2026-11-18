import { create } from 'zustand'
import type { User } from '@/types/domain'

export type { User }

interface AuthState {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (params: { user: User }) => void
  logout: () => void
  setLoading: (loading: boolean) => void
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  isLoading: true,
  login: ({ user }) => set({ user, isAuthenticated: true, isLoading: false }),
  logout: () => set({ user: null, isAuthenticated: false, isLoading: false }),
  setLoading: (loading) => set({ isLoading: loading }),
}))
