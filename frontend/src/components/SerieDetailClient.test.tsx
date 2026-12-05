import { describe, it, expect, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import SerieDetailClient from '@/components/SerieDetailClient'

const fullSerie = {
  id: 's1',
  name: 'Breaking Bad',
  year_start: 2008,
  year_end: 2013,
  genre: 'Drama, Crimen',
  poster: '/bb.jpg',
  plot: 'Un profesor de química se convierte en fabricante de metanfetamina.',
  creator: 'Vince Gilligan',
  actors: 'Bryan Cranston, Aaron Paul, Anna Gunn',
  imdb_rating: 9.5,
  total_seasons: 5,
  trailer_url: 'dQw4w9WgXcQ',
  episodes: [
    { id: 'e1', title: 'Pilot', season: 1, episode_number: 1, duration: 45 },
    { id: 'e2', title: "Cat's in the Bag", season: 1, episode_number: 2, duration: 45 },
    { id: 'e3', title: 'Peekaboo', season: 2, episode_number: 1, duration: 47 },
  ],
}

const antes = (a: Element, b: Element) =>
  Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)

describe('SerieDetailClient', () => {
  const selector = () => screen.getByRole('combobox', { name: 'Temporada' })

  it('ofrece un selector de temporadas sin capítulos a la vista', () => {
    render(<SerieDetailClient initialSerie={fullSerie} />)

    expect(screen.getAllByRole('option').map((o) => o.textContent)).toEqual([
      'Selecciona una temporada',
      'Temporada 1',
      'Temporada 2',
    ])
    expect(screen.queryByRole('link', { name: /Capítulo/ })).not.toBeInTheDocument()
  })

  it('muestra los capítulos de la temporada elegida y los oculta al volver al inicio', async () => {
    render(<SerieDetailClient initialSerie={fullSerie} />)

    await userEvent.selectOptions(selector(), 'Temporada 1')
    expect(screen.getAllByRole('link', { name: /Capítulo/ })).toHaveLength(2)

    await userEvent.selectOptions(selector(), 'Temporada 2')
    expect(screen.getAllByRole('link', { name: /Capítulo/ })).toHaveLength(1)

    await userEvent.selectOptions(selector(), 'Selecciona una temporada')
    expect(screen.queryByRole('link', { name: /Capítulo/ })).not.toBeInTheDocument()
  })

  it('nombra cada capítulo por su número y enlaza a su pantalla', async () => {
    render(<SerieDetailClient initialSerie={fullSerie} />)
    await userEvent.selectOptions(selector(), 'Temporada 1')

    expect(screen.getByRole('link', { name: /Capítulo 2/ })).toHaveAttribute(
      'href',
      '/series/s1/episodes/e2',
    )
    expect(screen.queryByText('Pilot')).not.toBeInTheDocument()
  })

  it('sigue el orden de la ficha de película, con los episodios tras el tráiler', () => {
    render(<SerieDetailClient initialSerie={fullSerie} />)
    const orden = [
      screen.getByRole('link', { name: '← Catálogo' }),
      screen.getByRole('heading', { level: 1, name: 'Breaking Bad' }),
      screen.getByText('2008–2013'),
      screen.getByTitle('Tráiler de Breaking Bad'),
      screen.getByRole('combobox', { name: 'Temporada' }),
      screen.getByText(fullSerie.plot),
      screen.getByText('Drama'),
      screen.getByText('Bryan Cranston'),
    ]

    orden.slice(1).forEach((elemento, i) => expect(antes(orden[i]!, elemento)).toBe(true))
    expect(screen.getByText('5 temporadas')).toBeInTheDocument()
    expect(screen.getByText('★ 9.5')).toBeInTheDocument()
  })

  it('vuelve a la lista de series, no a la de películas', () => {
    render(<SerieDetailClient initialSerie={fullSerie} />)

    expect(screen.getByRole('link', { name: '← Catálogo' })).toHaveAttribute('href', '/series')
  })

  it('incrusta el tráiler sin botón de reproducir ni póster', () => {
    render(<SerieDetailClient initialSerie={fullSerie} />)

    expect(screen.getByTitle('Tráiler de Breaking Bad')).toHaveAttribute(
      'src',
      expect.stringContaining('youtube.com/embed/dQw4w9WgXcQ'),
    )
    expect(screen.queryByRole('button', { name: /Reproducir/ })).not.toBeInTheDocument()
    expect(screen.queryByAltText('Breaking Bad')).not.toBeInTheDocument()
  })

  it('sin tráiler muestra el póster en su lugar', () => {
    const { container } = render(
      <SerieDetailClient initialSerie={{ ...fullSerie, trailer_url: null }} />,
    )

    expect(screen.getByAltText('Breaking Bad')).toHaveAttribute('src', '/bb.jpg')
    expect(container.querySelector('iframe')).not.toBeInTheDocument()
  })

  it('sin actores no muestra el reparto', () => {
    render(<SerieDetailClient initialSerie={{ ...fullSerie, actors: null }} />)

    expect(screen.queryByText('Reparto')).not.toBeInTheDocument()
  })
})
