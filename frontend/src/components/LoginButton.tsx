"use client"

import { useEffect, useState } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'

const AUTH_URL_PATH = '/users/auth/login-url'

interface AuthURLResponse {
  authorization_url: string
  code_verifier: string
  state: string
}

export function LoginButton() {
  const login = useAuthStore((state) => state.login)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleClick = async () => {
    setError(null)
    setLoading(true)
    try {
      const res: AuthURLResponse = await apiClient.post<AuthURLResponse>(
        AUTH_URL_PATH
      )
      // Persistir verifier y state antes de salir del frontend (PKCE)
      sessionStorage.setItem('cine_pkce_verifier', res.code_verifier)
      sessionStorage.setItem('cine_oauth_state', res.state)
      window.location.href = res.authorization_url
    } catch (err) {
      setError('No se pudo iniciar el flujo de autenticación')
      console.error('Error iniciando OAuth2 PKCE:', err)
    } finally {
      setLoading(false)
    }
  }

  return (
    <button
      onClick={handleClick}
      disabled={loading}
      className="bg-cine-accent text-white px-6 py-3 rounded-lg font-medium hover:opacity-90 transition flex items-center gap-2 disabled:opacity-60"
    >
      {loading ? 'Iniciando sesión...' : 'Iniciar sesión'}
    </button>
  )
}
