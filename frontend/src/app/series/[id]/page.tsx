"use client"

import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { SerieDetail } from '@/components/SerieDetail'

interface Serie {
  id: string
  name: string
  poster?: string | null
  year_start?: number | null
  year_end?: number | null
  genre?: string | null
  plot?: string | null
  creator?: string | null
  total_seasons?: number | null
  episodes?: Array<{
    id: string
    title: string
    season: number
    episode_number: number
    duration?: number | null
  }>
}

export function useSerie(serieId: string) {
  return useQuery({
    queryKey: ['serie', serieId],
    queryFn: async () => {
      return apiClient.get<Serie>(`/catalog/series/${serieId}`)
    },
    enabled: !!serieId,
  })
}

interface SeriePageProps {
  params: { id: string }
}

export default function SeriePage({ params }: SeriePageProps) {
  const { id } = params
  const { data, isLoading, error } = useSerie(id)

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary/70">Cargando serie...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando la serie</p>
      </div>
    )
  }

  if (!data) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Serie no encontrada</p>
      </div>
    )
  }

  return <SerieDetail serieId={data.id} />
}
