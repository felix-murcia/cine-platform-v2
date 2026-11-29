import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { apiClient } from '@/lib/api'
import { AdminMovieList } from '@/components/AdminMovieList'
import { FavoriteCard } from '@/components/FavoriteCard'
import { HistoryCard } from '@/components/HistoryCard'
import { MovieCard } from '@/components/MovieCard'
import { PosterImage } from '@/components/PosterImage'
import { VideoPlayer } from '@/components/VideoPlayer'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
}))

const EXTERNAL = 'https://m.media-amazon.com/p.jpg'
const ENDPOINT = '/api/v1/catalog/movies/m1/poster'

const renderWithQuery = (ui: React.ReactElement) =>
  render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>)

describe('ninguna pantalla de películas pide el póster fuera de la BD', () => {
  it.each([
    ['FavoriteCard', <FavoriteCard key="f" id="1" mediaType="movie" mediaId="m1" title="Dune" poster={EXTERNAL} userId="u" isFavorited />],
    ['HistoryCard', <HistoryCard key="h" id="1" mediaType="movie" mediaId="m1" title="Dune" poster={EXTERNAL} watchDate="2026-01-01" />],
    ['MovieCard', <MovieCard key="c" id="m1" title="Dune" has_poster poster={EXTERNAL} />],
    ['AdminMovieList', <AdminMovieList key="a" limit={20} offset={0} onEdit={vi.fn()} onDelete={vi.fn()} />],
  ])('%s', async (_, component) => {
    queryClient.clear()
    vi.mocked(apiClient.get).mockResolvedValue({
      items: [{ id: 'm1', title: 'Dune', poster: EXTERNAL }],
      total: 1,
      limit: 20,
      offset: 0,
    } as never)

    renderWithQuery(component)

    expect(await screen.findByRole('img', { name: 'Dune' })).toHaveAttribute('src', ENDPOINT)
  })

  it('VideoPlayer', () => {
    renderWithQuery(
      <VideoPlayer streamUrl="/s.mp4" poster={EXTERNAL} mediaId="m1" mediaType="movie" />
    )

    expect(screen.getByTestId('video-player')).toHaveAttribute('poster', ENDPOINT)
  })

  it('PosterImage muestra la imagen por defecto si la BD no tiene el póster', () => {
    render(<PosterImage src={ENDPOINT} alt="Dune" />)

    fireEvent.error(screen.getByTestId('poster-image'))

    expect(screen.getByTestId('poster-image')).toHaveAttribute('src', '/images/default.avif')
  })
})
