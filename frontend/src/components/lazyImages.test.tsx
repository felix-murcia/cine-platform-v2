import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { apiClient } from '@/lib/api'
import { AdminMovieList } from '@/components/AdminMovieList'
import { AdminSerieList } from '@/components/AdminSerieList'
import { FavoriteCard } from '@/components/FavoriteCard'
import { HistoryCard } from '@/components/HistoryCard'
import { SearchResults } from '@/components/SearchResults'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
}))

const page = (item: object) => ({ items: [item], total: 1, limit: 20, offset: 0 })
const item = { id: 'x', title: 'Dune', name: 'Dune', poster: '/p.jpg' }

describe('las imágenes de los listados se cargan en diferido', () => {
  it.each([
    [
      'FavoriteCard',
      <FavoriteCard key="f" id="1" mediaType="movie" mediaId="x" title="Dune" poster="/p.jpg" userId="u" isFavorited />,
    ],
    [
      'HistoryCard',
      <HistoryCard key="h" id="1" mediaType="movie" mediaId="x" title="Dune" poster="/p.jpg" watchDate="2026-01-01" />,
    ],
    ['SearchResults', <SearchResults key="s" results={[item]} query="dune" />],
    ['AdminMovieList', <AdminMovieList key="m" limit={20} offset={0} onEdit={vi.fn()} onDelete={vi.fn()} />],
    ['AdminSerieList', <AdminSerieList key="a" limit={20} offset={0} onEdit={vi.fn()} onDelete={vi.fn()} />],
  ])('%s', async (_, component) => {
    queryClient.clear()
    vi.mocked(apiClient.get).mockResolvedValue(page(item) as never)

    render(<QueryClientProvider client={queryClient}>{component}</QueryClientProvider>)

    expect(await screen.findByRole('img', { name: 'Dune' })).toHaveAttribute('loading', 'lazy')
  })
})
