"use client"

import { useAuthStore } from '@/stores/authStore'

interface AdminGuardProps {
  children: React.ReactNode
}

export function AdminGuard({ children }: AdminGuardProps) {
  const { user, isAuthenticated } = useAuthStore.getState()

  if (!isAuthenticated || !user) {
    return null
  }

  if (user.role !== 'admin') {
    return null
  }

  return <>{children}</>
}
