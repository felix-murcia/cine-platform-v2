import { describe, it, expect, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import SerieDetailClient from '@/components/SerieDetailClient'

vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: vi.fn() }),
}))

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

/** Cabecera = contenedor del póster dos niveles arriba (posterContainer -> headerSection). */
function getHeader(): HTMLElement {
  const poster = screen.getByAltText('Breaking Bad')
  return poster.parentElement?.parentElement as HTMLElement
}

describe('SerieDetailClient', () => {
  it('muestra por defecto los episodios de la primera temporada', async () => {
    render(<SerieDetailClient initialSerie={fullSerie} />)

    expect(screen.getByText(/Breaking Bad/)).toBeInTheDocument()
    expect(screen.getByText('Temporadas')).toBeInTheDocument()
    expect(screen.getByText('Temporada 1')).toBeInTheDocument()
    expect(screen.getByText('Pilot')).toBeInTheDocument()
    expect(screen.getByText("Cat's in the Bag")).toBeInTheDocument()
    expect(screen.queryByText('Peekaboo')).not.toBeInTheDocument()
  })

  it('cambia de episodios al seleccionar otra temporada', async () => {
    render(<SerieDetailClient initialSerie={fullSerie} />)

    expect(screen.getByText('Pilot')).toBeInTheDocument()

    await userEvent.click(screen.getByText('Temporada 2'))

    expect(screen.getByText('Peekaboo')).toBeInTheDocument()
    expect(screen.queryByText('Pilot')).not.toBeInTheDocument()
  })

  it('renderiza cabecera con póster, título, metadatos y géneros reales', async () => {
    render(<SerieDetailClient initialSerie={fullSerie} />)

    expect(screen.getByText(/Breaking Bad/)).toBeInTheDocument()
    expect(screen.getByAltText('Breaking Bad')).toHaveAttribute('src', '/bb.jpg')
    expect(screen.getByText('⭐ 9.5')).toBeInTheDocument()
    expect(screen.getByText('5 Temporadas')).toBeInTheDocument()
    expect(screen.getByText('Drama, Crimen')).toBeInTheDocument()

    const header = getHeader()
    expect(within(header).getByText(/Breaking Bad/)).toBeInTheDocument()
    expect(within(header).getByText('Drama, Crimen')).toBeInTheDocument()
  })

  it('muestra sinopsis y reparto fuera de la cabecera, a ancho completo', async () => {
    render(<SerieDetailClient initialSerie={fullSerie} />)

    const plot = 'Un profesor de química se convierte en fabricante de metanfetamina.'

    expect(screen.getByText(plot)).toBeInTheDocument()
    expect(screen.getByText('REPARTO')).toBeInTheDocument()
    expect(screen.getByText('Bryan Cranston')).toBeInTheDocument()
    expect(screen.getByText('Aaron Paul')).toBeInTheDocument()
    expect(screen.getByText('Anna Gunn')).toBeInTheDocument()

    const header = getHeader()
    expect(within(header).queryByText(plot)).not.toBeInTheDocument()
    expect(within(header).queryByText('REPARTO')).not.toBeInTheDocument()
  })

  it('renderiza el iframe del tráiler dentro de la cabecera cuando existe trailer_url', async () => {
        const { container } = render(<SerieDetailClient initialSerie={fullSerie} />)

    expect(screen.getByText(/Breaking Bad/)).toBeInTheDocument()

    const iframe = container.querySelector('iframe[src*="youtube.com/embed/dQw4w9WgXcQ"]')
    expect(iframe).toBeInTheDocument()
    expect(iframe).toHaveAttribute('src', expect.stringContaining('rel=0'))

    const header = getHeader()
    expect(within(header).getByTitle('Trailer')).toBeInTheDocument()
  })

  it('no renderiza iframe y muestra aviso cuando no hay trailer_url', async () => {
    const serie = { ...fullSerie, trailer_url: null }

    const { container } = render(<SerieDetailClient initialSerie={serie} />)

    expect(screen.getByText(/Breaking Bad/)).toBeInTheDocument()
    expect(screen.getByText('No hay tráiler disponible')).toBeInTheDocument()
    expect(container.querySelector('iframe')).not.toBeInTheDocument()
  })

  it('renderiza el reparto vacío cuando no hay actores', async () => {
    const serie = { ...fullSerie, actors: null }

    render(<SerieDetailClient initialSerie={serie} />)

    expect(screen.getByText(/Breaking Bad/)).toBeInTheDocument()
    expect(screen.getByText('REPARTO')).toBeInTheDocument()
    expect(screen.queryByText('Bryan Cranston')).not.toBeInTheDocument()
  })
})
