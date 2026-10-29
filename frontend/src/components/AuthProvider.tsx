"use client"

import { useEffect } from 'react'

import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'

export type { User } from '@/stores/authStore'

/**
 * Proveedor de sesion.
 *
 * Al montar, si no hay usuario en el store, llama a GET /users/auth/me para
 * rehidratar el authStore desde la cookie de sesion (cerra el gap de US-002:
 * "el frontend no sabe quien es el usuario tras un F5"). Si la peticion falla
 * (401 / sin sesion), el store se queda vacio y la app sigue como no autenticada.
 */
export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
  const login = useAuthStore((state) => state.login)
  const user = useAuthStore((state) => state.user)

  useEffect(() => {
    if (user) return

    let cancelled = false

    apiClient
      .get<{
        id: string
        email: string
        username: string
        role: string
        avatar_url?: string | null
      }>('/users/auth/me')
      .then((data) => {
        if (!cancelled) {
          login({ user: data })
        }
      })
      .catch(() => {
        // Sin sesion valida: el store se queda vacio (no autenticado).
        // No redirigimos aqui; cada pagina decide que mostrar.
      })

    return () => {
      cancelled = true
    }
  }, [login, user])

  return <>{children}</>
}
