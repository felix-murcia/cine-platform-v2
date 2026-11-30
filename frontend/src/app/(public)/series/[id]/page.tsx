'use client'

import { useQuery } from '@tanstack/react-query'
import SerieDetailClient, { type Serie } from '@/components/SerieDetailClient'
import { apiClient } from '@/lib/api'

interface SeriePageProps {
  params: { id: string }
}

export default function SeriePage({ params }: SeriePageProps) {
  const { data: serie, isPending } = useQuery({
    queryKey: ['serie', params.id],
    queryFn: () => apiClient.get<Serie>(`/catalog/series/${params.id}`),
  })

  if (isPending) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando serie...</p>
      </div>
    )
  }

  if (!serie) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Serie no encontrada</p>
      </div>
    )
  }

  return <SerieDetailClient initialSerie={serie} />
}
