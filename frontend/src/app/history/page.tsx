"use client"

import { HistoryList } from '@/components/HistoryList'
import { useAuthStore } from '@/stores/authStore'

export default function HistoryPage() {
  const { user } = useAuthStore.getState()

  if (!user) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <p className="text-cine-secondary/70 mb-4">Inicia sesión para ver tu historial</p>
        <a
          href="/login"
          className="bg-cine-accent text-white px-6 py-3 rounded inline-block"
        >
          Iniciar sesión con Google
        </a>
      </div>
    )
  }

  return <HistoryList userId={user.id} />
}
