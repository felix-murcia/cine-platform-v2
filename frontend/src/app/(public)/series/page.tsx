"use client"

export const dynamic = 'force-dynamic'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { SerieCard } from '@/components/SerieCard'

interface SerieItem {
  id: string
  name: string
  poster?: string | null
  year_start?: number | null
  genre?: string | null
}

interface SeriePage {
  items: SerieItem[]
  total: number
  limit: number
  offset: number
}

 function useSeries(limit = 20, offset = 0) {
  return useQuery({
    queryKey: ['series', limit, offset],
    queryFn: async () => {
      const data = await apiClient.get<SeriePage>(
        `/catalog/series?limit=${limit}&offset=${offset}`
      )
      return data
    },
  })
}

export default function SeriesPage() {
  const { data, isLoading, error } = useSeries(24, 0)

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando series...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando series</p>
      </div>
    )
  }

  if (!data || data.items.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">No hay series disponibles</p>
      </div>
    )
  }

  return (
    <div className="space-y-8">
      {/* Page topbar */}
      <div className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Catálogo</span>
          <h1 className="page-heading">Series</h1>
        </div>
        <div className="page-topbar-right flex items-center gap-4">
          <div className="relative group">
            <button className="flex items-center gap-2 px-3 py-2 rounded-lg border border-white-7 bg-[#111111] hover:bg-[#141414] hover:border-amber-500/50 transition-all">
              <img src="/static/images/default.avif" alt="Perfil" className="w-8 h-8 rounded-full object-cover border border-white-7" />
              <span className="hidden sm:block text-sm font-medium text-white">Administrador del Sistema</span>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="text-slate-400">
                <path d="M6 9l6 6 6-6" />
              </svg>
            </button>
            <div className="absolute right-0 mt-2 w-56 bg-[#111111] border border-white-7 rounded-lg shadow-xl shadow-black-60 hidden group-hover:block z-50">
              <div className="px-4 py-3 border-b border-white-7">
                <div className="flex flex-col gap-1">
                  <strong className="text-white text-sm">Administrador del Sistema</strong>
                  <span className="text-slate-500 text-xs">admin@cine.local</span>
                </div>
              </div>
              <div className="border-y border-white-7">
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><circle cx="12" cy="8" r="4" /><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" /></svg>
                  Mi Perfil
                </button>
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><circle cx="12" cy="12" r="3" /><path d="M19.07 4.93a10 10 0 0 1 0 14.14M4.93 4.93a10 10 0 0 0 0 14.14" /></svg>
                  Configuración
                </button>
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M9 11l3 3L22 4" /><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" /></svg>
                  Mi Watchlist
                </button>
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M12 5v14M5 12h14" /></svg>
                  Proponer película / serie
                </button>
                <div className="border-t border-white-7"></div>
                <a href="/logout" className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><polyline points="16 17 21 12 16 7" /><line x1="21" y1="12" x2="9" y2="12" /></svg>
                  Cerrar Sesión
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div className="flex flex-wrap gap-8">
        {data.items.map((serie) => (
          <div key={serie.id} className="min-w-[200px]">
            <SerieCard
              id={serie.id}
              name={serie.name}
              poster={serie.poster}
              year_start={serie.year_start}
              genre={serie.genre}
            />
          </div>
        ))}
      </div>
    </div>
  )
}
