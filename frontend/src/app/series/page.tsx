"use client"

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

export function useSeries(limit = 20, offset = 0) {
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
        <p className="text-cine-secondary/70">Cargando series...</p>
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
        <p className="text-cine-secondary/70">No hay series disponibles</p>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold text-cine-secondary mb-8">Series</h1>
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
        {data.items.map((serie) => (
          <SerieCard
            key={serie.id}
            id={serie.id}
            name={serie.name}
            poster={serie.poster}
            year_start={serie.year_start}
            genre={serie.genre}
          />
        ))}
      </div>
    </div>
  )
}
