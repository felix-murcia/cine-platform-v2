"use client"

import { useEffect } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'

export function LoginButton() {
  const login = useAuthStore((state) => state.login)

  useEffect(() => {
    if (typeof window === 'undefined' || !(window as any).google) return
    ;(window as any).google.accounts.id.initialize({
      client_id: process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || '',
      callback: (response: { credential: string }) => {
        handleGoogleResponse(response.credential)
      },
    })
  }, [])

  const handleGoogleResponse = async (credential: string) => {
    try {
      const res: any = await apiClient.post(
        `/users/auth/login-google?id_token=${encodeURIComponent(credential)}`
      )
      login({
        token: res.access_token,
        user: {
          id: res.user?.id || '',
          email: res.user?.email || '',
          username: res.user?.username || '',
          role: res.user?.role || 'user',
          avatar_url: res.user?.avatar_url || null,
        },
      })
      window.location.href = '/'
    } catch (error) {
      console.error('Error en login con Google:', error)
    }
  }

  const handleClick = () => {
    if (typeof window !== 'undefined' && (window as any).google) {
      ;(window as any).google.accounts.id.prompt()
    } else {
      console.warn('Google Identity Services no disponible')
    }
  }

  return (
    <button
      onClick={handleClick}
      className="bg-cine-accent text-white px-6 py-3 rounded-lg font-medium hover:opacity-90 transition flex items-center gap-2"
    >
      <svg
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="currentColor"
        aria-hidden="true"
      >
        <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09" />
        <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23" />
        <path d="M5.84 14.09c-.22-.66-.36-1.39-.36-2.19 0-.79.14-1.53.36-2.25H2.18v2.84c1.13.71 2.39 1.19 3.66 1.19 1.16 0 2.22-.3 3.06-.85z" />
        <path d="M12 5.38c1.62 0 3.06.55 4.21 1.56l3.15-3.15C17.12 2.15 14.66 1 12 1 7.3 1 3.47 4.13 2.18 7.96h3.66c.47-.89.8-1.88.96-2.94zm0 2.16c1.01 0 1.89.6 2.2 1.45h-4.4c.31-.85 1.19-1.45 2.2-1.45" />
      </svg>
      Iniciar sesión con Google
    </button>
  )
}
