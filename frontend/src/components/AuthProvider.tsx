"use client"

import { useEffect } from 'react'
import { usePathname } from 'next/navigation'

import { useAuthStore, type User } from '@/stores/authStore'
import { apiClient } from '@/lib/api'

export type { User } from '@/stores/authStore'

/**
 * Proveedor de sesion.
 *
 * Comprueba la sesion con GET /users/auth/me al montar y en cada cambio de
 * pantalla: las lecturas del catalogo no fallan sin sesion, asi que es la unica
 * forma de detectar que ha caducado. Sin sesion, lleva a /login (hallazgo 123).
 *
 * Un fallo que no sea 401 (backend caido) no cierra la sesion.
 */
export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
  const login = useAuthStore((state) => state.login)
  const logout = useAuthStore((state) => state.logout)
  const setLoading = useAuthStore((state) => state.setLoading)
  const pathname = usePathname()

  useEffect(() => {
    let cancelled = false

    apiClient
      .get<User>('/users/auth/me')
      .then((data) => {
        if (!cancelled) {
          login({ user: data })
        }
      })
      .catch((error: Error) => {
        if (cancelled) {
          return
        }
        if (error.message.startsWith('API error 401')) {
          logout()
          window.location.replace('/login')
          return
        }
        setLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [login, logout, setLoading, pathname])

  return <>{children}</>
}
