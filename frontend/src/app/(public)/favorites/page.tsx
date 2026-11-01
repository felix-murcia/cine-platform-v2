"use client"

import { FavoriteList } from '@/components/FavoriteList'
import { useAuthStore } from '@/stores/authStore'

export const dynamic = 'force-dynamic'

export default function FavoritesPage() {
  const { user, isLoading } = useAuthStore()

  // Mientras se resuelve la sesion, mostramos skeleton en lugar de
  // "Inicia sesion" (evita flash tras un F5).
  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70 animate-pulse">Cargando sesión...</p>
      </div>
    )
  }

  if (!user) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <p className="text-cine-secondary-70 mb-4">Inicia sesión para ver tus favoritos</p>
        <a
          href="/login"
          className="bg-cine-accent text-white px-6 py-3 rounded inline-block"
        >
          Iniciar sesión
        </a>
      </div>
    )
  }

  return <FavoriteList userId={user.id} />
}
