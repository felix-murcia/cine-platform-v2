import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { apiClient } from '@/lib/api'
import { SerieEpisodePlayer } from './SerieEpisodePlayer'

vi.mock('@/lib/api', () => ({ apiClient: { get: vi.fn() } }))
vi.mock('@/components/VideoPlayer', () => ({
  VideoPlayer: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}))

const mostrar = (titulo: string) => {
  vi.mocked(apiClient.get).mockImplementation(async (url: string) =>
    url.startsWith('/catalog/')
      ? { id: 's1', name: 'The Strain', episodes: [{ id: 'abcdef123', season: 4, episode_number: 7, title: titulo }] }
      : { stream_url: '/s' },
  )
  render(
    <QueryClientProvider client={new QueryClient()}>
      <SerieEpisodePlayer
        user={{ id: 'u', email: 'a@b.c', username: 'u', role: 'user' }}
        serieId="s1"
        episodeId="abcdef123"
      />
    </QueryClientProvider>,
  )
}

describe('título del episodio (hallazgo 128)', () => {
  it('muestra serie, temporada, número y título del episodio', async () => {
    mostrar('El asalto')

    expect((await screen.findByRole('heading', { level: 1 })).textContent).toBe('The Strain')
    expect(screen.getByText('Temporada 4 · Episodio 7 · El asalto')).toBeTruthy()
    expect(screen.queryByText(/abcdef/)).toBeNull()
  })

  it('no repite el nombre de la serie como título del episodio', async () => {
    mostrar('The Strain')

    expect(await screen.findByText('Temporada 4 · Episodio 7')).toBeTruthy()
  })
})
