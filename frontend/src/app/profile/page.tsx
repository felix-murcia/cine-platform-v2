"use client"

import { useQuery } from '@tanstack/react-query'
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

export function useUser(userId: string) {
  return useQuery({
    queryKey: ['user', userId],
    queryFn: async () => {
      return apiClient.get<User>(`/users/${userId}`)
    },
    enabled: !!userId,
  })
}

export default function ProfilePage() {
  const { user } = useAuthStore.getState()

  if (!user) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <p className="text-cine-secondary/70 mb-4">Inicia sesión para ver tu perfil</p>
        <a
          href="/login"
          className="bg-cine-accent text-white px-6 py-3 rounded inline-block"
        >
          Iniciar sesión
        </a>
      </div>
    )
  }

  const { data, isLoading, error } = useUser(user.id)

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary/70">Cargando perfil...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando el perfil</p>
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

  return <ProfileCard user={data} />
}
