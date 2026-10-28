"use client"

import { useEffect, useState, Suspense } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'

interface TokenResponse {
  access_token: string
  token_type?: string
}

interface User {
  id: string
  email: string
  username: string
  role: string
  avatar_url?: string | null
}

export const dynamic = 'force-dynamic'

function AuthCallbackContent() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const handleCallback = async () => {
      try {
        const code = searchParams.get('code')
        const state = searchParams.get('state')
        const errorParam = searchParams.get('error')

        if (errorParam) {
          throw new Error(`OAuth2 server error: ${errorParam}`)
        }
        if (!code) {
          throw new Error('Falta el código de autorización')
        }

        const storedState = sessionStorage.getItem('cine_oauth_state')
        const codeVerifier = sessionStorage.getItem('cine_pkce_verifier')

        if (!storedState || state !== storedState) {
          throw new Error('State inválido (posible ataque CSRF)')
        }
        if (!codeVerifier) {
          throw new Error('Falta el code_verifier de PKCE')
        }

        // Intercambiar code por access token
        const tokenRes: TokenResponse = await apiClient.post<TokenResponse>(
          `/users/auth/token?code=${encodeURIComponent(code)}&code_verifier=${encodeURIComponent(codeVerifier)}`
        )

        const accessToken = tokenRes.access_token
        if (!accessToken) {
          throw new Error('El servidor OAuth2 no devolvió access_token')
        }

        // Obtener perfil del usuario autenticado
        const meRes: any = await apiClient.get('/users/auth/me', {
          headers: { Authorization: `Bearer ${accessToken}` },
        })

        const user: User = {
          id: String(meRes.sub ?? meRes.id ?? ''),
          email: String(meRes.email ?? ''),
          username: String(meRes.username ?? meRes.email ?? ''),
          role: String(meRes.role ?? 'user'),
          avatar_url: meRes.avatar_url ?? null,
        }

        useAuthStore.getState().login({ token: accessToken, user })

        // Limpiar datos de PKCE
        sessionStorage.removeItem('cine_pkce_verifier')
        sessionStorage.removeItem('cine_oauth_state')

        router.replace('/')
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Error de autenticación')
        console.error('Error en callback OAuth2:', err)
      } finally {
        setLoading(false)
      }
    }

    void handleCallback()
  }, [searchParams, router])

  if (loading) {
    return (
      <main className="min-h-screen bg-cine-primary text-cine-secondary flex items-center justify-center">
        <p className="text-cine-secondary">Iniciando sesión...</p>
      </main>
    )
  }

  if (error) {
    return (
      <main className="min-h-screen bg-cine-primary text-cine-secondary flex items-center justify-center p-4">
        <div className="max-w-md mx-auto text-center">
          <h2 className="text-lg font-semibold mb-2">Error al iniciar sesión</h2>
          <p className="text-sm text-cine-secondary/80">{error}</p>
          <button
            onClick={() => router.replace('/login')}
            className="mt-6 underline text-cine-accent"
          >
            Volver a intentar
          </button>
        </div>
      </main>
    )
  }

  return null
}

export default function AuthCallbackPage() {
  return (
    <Suspense fallback={<p>Cargando...</p>}>
      <AuthCallbackContent />
    </Suspense>
  )
}
