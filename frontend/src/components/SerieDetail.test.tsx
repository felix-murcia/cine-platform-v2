import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { SerieDetail } from '@/components/SerieDetail'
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
      expect(screen.getByText('Breaking Bad')).toBeInTheDocument()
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
})
