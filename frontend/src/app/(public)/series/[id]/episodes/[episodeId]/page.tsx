import { requireAuth } from '../../../../auth'
import { SerieEpisodePlayer } from './SerieEpisodePlayer'
import { headers } from 'next/headers'

interface SerieEpisodePlayPageProps {
  params: Promise<{ id: string; episodeId: string }>
}

export default async function SerieEpisodePlayPage({
  params,
}: SerieEpisodePlayPageProps) {
  const { id: serieId, episodeId } = await params
  const headersList = await headers()
  const referer = headersList.get('referer') || ''
  const currentPath = `/series/${serieId}/episodes/${episodeId}`
  const user = await requireAuth(currentPath)

  return <SerieEpisodePlayer user={user} serieId={serieId} episodeId={episodeId} />
}