"use client"

export const dynamic = 'force-dynamic'
import { SerieDetail } from '@/components/SerieDetail'
import { useSerie } from '@/hooks/useSeries'

interface SeriePageProps {
  params: { id: string }
}

export default function SeriePage({ params }: SeriePageProps) {
  const { id } = params
  const { data, isLoading, error } = useSerie(id)

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando serie...</p>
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
