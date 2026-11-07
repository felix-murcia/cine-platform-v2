import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { SeasonsSelector } from '@/components/SeasonsSelector'

interface FakeEp {
  id: string
  title: string
  season: number
  episode_number: number
}

const makeEpisodes = (season: number, count: number): FakeEp[] =>
  Array.from({ length: count }, (_, i) => ({
    id: `e${season}-${i + 1}`,
    title: `Episodio ${i + 1}`,
    season,
    episode_number: i + 1,
  }))

describe('SeasonsSelector', () => {
  it('renderiza las temporadas en una fila horizontal (flex-row)', () => {
    const episodesBySeason = new Map<number, FakeEp[]>([
      [1, makeEpisodes(1, 3)],
      [2, makeEpisodes(2, 5)],
      [3, makeEpisodes(3, 2)],
    ])
    const seasons = [1, 2, 3]

    render(
      <SeasonsSelector
        seasons={seasons}
        episodesBySeason={episodesBySeason}
        selectedSeason={1}
        onSeasonSelect={() => {}}
      />
    )

    const container = screen.getByTestId('seasons-selector')
    expect(container).toHaveClass('flex-row')
  })

  it('resalta la temporada seleccionada con el color cian de marca', () => {
    const episodesBySeason = new Map<number, FakeEp[]>([
      [1, makeEpisodes(1, 3)],
      [2, makeEpisodes(2, 5)],
    ])
    const seasons = [1, 2]

    render(
      <SeasonsSelector
        seasons={seasons}
        episodesBySeason={episodesBySeason}
        selectedSeason={2}
        onSeasonSelect={() => {}}
      />
    )

    const active = screen.getByText('Temporada 2').closest('button')
    expect(active).toHaveClass('border-[#00E5FF]')
    expect(active).toHaveClass('bg-[#00E5FF]')
  })
})
