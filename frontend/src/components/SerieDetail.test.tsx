import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import SerieDetail from '@/components/SerieDetail'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)

const renderWithQueryClient = (component: React.ReactElement) => {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
})

describe('SerieDetail', () => {
  it('renderiza detalles de la serie con lista de episodios', async () => {
    mockGet.mockResolvedValue({
      id: 's1',
      name: 'Breaking Bad',
      year_start: 2008,
      year_end: 2013,
      genre: 'Drama',
      poster: '/bb.jpg',
      plot: 'Un profesor de química se convierte en fabricante de metanfetamina.',
      creator: 'Vince Gilligan',
      total_seasons: 5,
      episodes: [
        { id: 'e1', title: 'Pilot', season: 1, episode_number: 1, duration: 45 },
        { id: 'e2', title: 'Cat\'s in the Bag', season: 1, episode_number: 2, duration: 45 },
      ],
    } as any)

    renderWithQueryClient(<SerieDetail serieId="s1" />)

    await waitFor(() => {
      expect(screen.getByText(/Breaking Bad/)).toBeInTheDocument()
      // Por defecto se muestra la vista de temporadas (no los episodios sueltos)
      expect(screen.getByText('Temporadas')).toBeInTheDocument()
      expect(screen.getByText('Temporada 1')).toBeInTheDocument()
      // Los episodios no están visibles hasta seleccionar una temporada
      expect(screen.queryByText('Pilot')).not.toBeInTheDocument()
    })

    // Al hacer click en una temporada se muestran sus episodios
    await userEvent.click(screen.getByText('Temporada 1'))
    await waitFor(() => {
      expect(screen.getByText('Pilot')).toBeInTheDocument()
      expect(screen.getByText("Cat's in the Bag")).toBeInTheDocument()
      expect(screen.getByText('Temporada 1')).toBeInTheDocument()
    })

    expect(mockGet).toHaveBeenCalledWith('/catalog/series/s1')
  })

  it('muestra estado vacío cuando no hay serie', async () => {
    mockGet.mockResolvedValue(null as any)

    renderWithQueryClient(<SerieDetail serieId="inexistente" />)

    await waitFor(() => {
      expect(screen.getByText(/no se encontró la serie/i)).toBeInTheDocument()
    })
  })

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
    episodes: [
      { id: 'e1', title: 'Pilot', season: 1, episode_number: 1, duration: 45 },
    ],
  }

  it('renderiza cabecera con póster, título, año, metadatos, géneros y sinopsis', async () => {
    mockGet.mockResolvedValue(fullSerie as any)

    const { container } = renderWithQueryClient(<SerieDetail serieId="s1" />)

    await waitFor(() => {
      expect(screen.getByText(/Breaking Bad/)).toBeInTheDocument()
      expect(screen.getByAltText('Breaking Bad')).toBeInTheDocument()
      expect(screen.getByText('(2008 – 2013)')).toBeInTheDocument()
      expect(screen.getByText('⭐ 9.5')).toBeInTheDocument()
      expect(screen.getByText('5 Temporadas')).toBeInTheDocument()
      expect(screen.getByText(/Drama/)).toBeInTheDocument()
      expect(screen.getByText(/Crimen/)).toBeInTheDocument()
      expect(
        screen.getByText(
          'Un profesor de química se convierte en fabricante de metanfetamina.'
        )
      ).toBeInTheDocument()
    })
  })

  it('renderiza sección de reparto con los actores', async () => {
    mockGet.mockResolvedValue(fullSerie as any)

    const { container } = renderWithQueryClient(<SerieDetail serieId="s1" />)

    await waitFor(() => {
      expect(screen.getByText('REPARTO')).toBeInTheDocument()
      expect(screen.getByText('Bryan Cranston')).toBeInTheDocument()
      expect(screen.getByText('Aaron Paul')).toBeInTheDocument()
      expect(screen.getByText('Anna Gunn')).toBeInTheDocument()
    })
  })

  it('renderiza el reparto como sección independiente debajo de la cabecera', async () => {
    mockGet.mockResolvedValue(fullSerie as any)

    renderWithQueryClient(<SerieDetail serieId="s1" />)

    await waitFor(() => {
      expect(screen.getByText('REPARTO')).toBeInTheDocument()
    })

    const header = screen.getByAltText('Breaking Bad').closest('.mb-12') as HTMLElement
    expect(header).not.toBeNull()
    expect(within(header).queryByText('REPARTO')).not.toBeInTheDocument()
    expect(screen.getByText('REPARTO').closest('.mb-12')).not.toBe(header)
  })

  it('no renderiza sección de reparto cuando no hay actores', async () => {
    mockGet.mockResolvedValue({ ...fullSerie, actors: null } as any)

    renderWithQueryClient(<SerieDetail serieId="s1" />)

    await waitFor(() => {
      expect(screen.getByText(/Breaking Bad/)).toBeInTheDocument()
    })
    expect(screen.queryByText('REPARTO')).not.toBeInTheDocument()
  })

  it('renderiza el iframe de YouTube del tráiler cuando existe trailer_url', async () => {
    mockGet.mockResolvedValue({ ...fullSerie, trailer_url: 'dQw4w9WgXcQ' } as any)

    const { container } = renderWithQueryClient(<SerieDetail serieId="s1" />)

    await waitFor(() => {
      const iframe = container.querySelector('iframe[src*="youtube.com/embed/dQw4w9WgXcQ"]')
      expect(iframe).toBeInTheDocument()
      expect(iframe).toHaveAttribute(
        'src',
        expect.stringContaining('autoplay=0')
      )
      expect(iframe).toHaveClass('w-full')
      expect(iframe).toHaveClass('h-full')
      const trailerContainer = container.querySelector('.aspect-video')
      expect(trailerContainer).toBeInTheDocument()
      expect(trailerContainer).toHaveClass('w-full')
      expect(trailerContainer).toHaveClass('rounded-lg')
      expect(trailerContainer).toHaveClass('border-[#00E5FF]/30')
    })
  })

  it('no renderiza iframe de tráiler cuando no hay trailer_url', async () => {
    mockGet.mockResolvedValue({ ...fullSerie, trailer_url: null } as any)

    const { container } = renderWithQueryClient(<SerieDetail serieId="s1" />)

    await waitFor(() => {
      expect(screen.getByText(/Breaking Bad/)).toBeInTheDocument()
      expect(screen.getByText('No hay tráiler disponible')).toBeInTheDocument()
    })
    expect(container.querySelector('iframe')).not.toBeInTheDocument()
  })
})
