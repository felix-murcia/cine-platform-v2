"use client"

import { useQuery } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { ProfileCard } from '@/components/ProfileCard'

interface User {
  id: string
  email: string
  username: string
  role: string
  avatar_url?: string | null
  last_login?: string | null
  created_at?: string | null
}

function useMe() {
  return useQuery({
    queryKey: ['me'],
    queryFn: async () => {
      return apiClient.get<User>('/users/auth/me')
    },
    retry: false,
  })
}

export default function ProfilePage() {
  const { logout } = useAuthStore()
  const router = useRouter()
  const { data, isLoading, error } = useMe()

  const handleLogout = async () => {
    try {
      await apiClient.post('/users/auth/logout')
    } catch {
      // Si la peticion falla, igual limpiamos el store localmente.
    }
    logout()
    router.push('/login')
  }

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando perfil...</p>
      </div>
    )
  }

  if (error) {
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

  if (!data) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Usuario no encontrado</p>
      </div>
    )
  }

  return (
    <div className="max-w-2xl mx-auto py-8">
      <ProfileCard user={data} />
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
