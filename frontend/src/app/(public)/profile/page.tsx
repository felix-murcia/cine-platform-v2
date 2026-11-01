"use client"

import { useRouter } from 'next/navigation'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { ProfileCard } from '@/components/ProfileCard'

export const dynamic = 'force-dynamic'

interface User {
  id: string
  email: string
  username: string
  role: string
  avatar_url?: string | null
  last_login?: string | null
  created_at?: string | null
}

export default function ProfilePage() {
  const { user, isLoading, logout } = useAuthStore()
  const router = useRouter()

  // Mientras se resuelve la sesion, mostramos skeleton en lugar de
  // "Inicia sesion" -> flash evitable tras un F5.
  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70 animate-pulse">Cargando perfil...</p>
      </div>
    )
  }

  if (!user) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <p className="text-cine-secondary-70 mb-4">Inicia sesion para ver tu perfil</p>
        <a
          href="/login"
          className="bg-cine-accent text-white px-6 py-3 rounded inline-block"
        >
          Iniciar sesion
        </a>
      </div>
    )
  }

  const handleLogout = async () => {
    try {
      const csrfToken = document.cookie.split('; ').find(row => row.startsWith('cine_csrf_token='))?.split('=')[1]
      await apiClient.post('/users/auth/logout', {}, {
        headers: csrfToken ? { 'X-CSRF-Token': csrfToken } : {},
      })
    } catch {
      // Si la peticion falla, igual limpiamos el store localmente.
    }
    logout()
    router.push('/login')
  }

  return (
    <div className="max-w-2xl mx-auto py-8">
      <ProfileCard user={user as User} />
      <div className="mt-6 flex justify-end">
        <button
          onClick={handleLogout}
          className="bg-cine-accent text-white px-6 py-3 rounded-lg font-medium hover:opacity-90 transition inline-block"
        >
          Cerrar sesion
        </button>
      </div>
    </div>
  )
}
