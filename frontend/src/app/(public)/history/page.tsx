"use client"

import { HistoryList } from '@/components/HistoryList'
import { useAuthStore } from '@/stores/authStore'

export const dynamic = 'force-dynamic'

export default function HistoryPage() {
  const { user, isLoading } = useAuthStore()

  // Mientras se resuelve la sesion (hidratacion via cookie), mostramos
  // skeleton en lugar de "Inicia sesion" (evita flash tras un F5).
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
        <p className="text-cine-secondary-70 mb-4">Inicia sesión para ver tu historial</p>
        <a
          href="/login"
          className="bg-cine-accent text-white px-6 py-3 rounded inline-block"
        >
          Iniciar sesión
        </a>
      </div>
    )
  }

  return <HistoryList userId={user.id} />
}
