import { Suspense } from 'react'
import SerieDetailClient from '@/components/SerieDetailClient'
import { getSerieServer, Serie } from '@/lib/server/series'

interface SeriePageProps {
  params: { id: string }
}

export default async function SeriePage({ params }: SeriePageProps) {
  const { id } = params
  const serie = await getSerieServer(id)

  if (!serie) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Serie no encontrada</p>
      </div>
    )
  }

  return (
    <Suspense fallback={<div className="flex flex-col items-center justify-center py-20"><p className="text-cine-secondary-70">Cargando serie...</p></div>}>
      <SerieDetailClient initialSerie={serie} />
    </Suspense>
  )
}
