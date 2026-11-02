"use client"

export const dynamic = 'force-dynamic'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { SerieCard } from '@/components/SerieCard'
import UserDropdown from '@/components/UserDropdown'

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
          <UserDropdown />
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
