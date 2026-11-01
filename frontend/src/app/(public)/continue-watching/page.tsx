"use client"

import { useQuery } from '@tanstack/react-query'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import Link from 'next/link'

export const dynamic = 'force-dynamic'

interface ProgressItem {
  id: string
  user_id: string
  media_type: string
  media_id: string
  position: number
  duration: number
  is_completed: boolean
  watch_count: number
}

function useContinueWatching(userId: string | null) {
  return useQuery({
    queryKey: ['continue-watching', userId],
    queryFn: async () => {
      const data = await apiClient.get<ProgressItem[]>(
        '/player/continue-watching/me'
      )
      return data
    },
    enabled: !!userId,
  })
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${String(s).padStart(2, '0')}`
}

export default function ContinueWatchingPage() {
  // Suscripcion al store: al rehidratar la sesion debe re-renderizar (R-27a).
  const user = useAuthStore((state) => state.user)
  const userId = user?.id || null

  const { data, isLoading, error } = useContinueWatching(userId)

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando continuar viendo...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando continuar viendo</p>
      </div>
    )
  }

  if (!userId) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <p className="text-cine-secondary-70 mb-4">Inicia sesión para ver tu progreso</p>
        <a href="/login" className="bg-cine-accent text-white px-6 py-3 rounded inline-block">
          Iniciar sesión
        </a>
      </div>
    )
  }

  if (!data || data.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <p className="text-cine-secondary-70">No hay contenido en progreso</p>
        <Link
          href="/catalog"
          className="mt-6 bg-cine-accent text-white px-6 py-3 rounded inline-block"
        >
          Ir al catálogo
        </Link>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold text-cine-secondary mb-8">Continuar viendo</h1>
      {!userId || !data || data.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-20 text-center">
          {!userId && (
            <>
              <p className="text-cine-secondary-70 mb-4">Inicia sesión para ver tu progreso</p>
              <a href="/login" className="bg-cine-accent text-white px-6 py-3 rounded inline-block">
                Iniciar sesión
              </a>
            </>
          )}
          {userId && (!data || data.length === 0) && (
            <p className="text-cine-secondary-70">No hay contenido en progreso</p>
          )}
          {userId && data && data.length > 0 && false && null}
        </div>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-6">
          {data.map((item) => {
            const canResume = item.position > 0 && !item.is_completed
            const progressPct = item.duration > 0 ? (item.position / item.duration) * 100 : 0
            return (
              <div
                key={item.id}
                className="bg-cine-secondary-10 rounded-lg overflow-hidden border border-cine-secondary-20"
              >
                <Link href={`/movies/${item.media_id}`} className="block">
                  <div className="h-48 bg-cine-secondary-20 flex items-center justify-center relative">
                    <span className="text-cine-secondary-50 text-sm">
                      {item.media_type === 'movie' ? 'Película' : 'Contenido'}
                    </span>
                    {canResume && (
                      <div className="absolute top-2 right-2 bg-cine-accent text-white text-xs px-2 py-1 rounded">
                        Reanudar
                      </div>
                    )}
                    <div
                      className="absolute bottom-0 left-0 right-0 h-1 bg-cine-secondary-30"
                    >
                      <div
                        className="h-full bg-cine-accent"
                        style={{ width: `${Math.min(progressPct, 100)}%` }}
                      />
                    </div>
                  </div>
                </Link>
                <div className="p-3">
                  <h3 className="font-semibold text-cine-secondary">{item.media_id}</h3>
                  <p className="text-sm text-cine-secondary-70">
                    {formatTime(item.position)} / {formatTime(item.duration)}
                  </p>
                  {canResume && (
                    <p className="text-xs text-cine-accent mt-1">
                      ✓ Puedes continuar viendo
                    </p>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
