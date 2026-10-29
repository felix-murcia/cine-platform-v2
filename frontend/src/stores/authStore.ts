import { create } from 'zustand'

export interface User {
  id: string
  email: string
  username: string
  role: string
  avatar_url?: string | null
}

interface AuthState {
  user: User | null
  isAuthenticated: boolean
  login: (params: { user: User }) => void
  logout: () => void
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  login: ({ user }) => set({ user, isAuthenticated: true }),
  logout: () => set({ user: null, isAuthenticated: false }),
}))
