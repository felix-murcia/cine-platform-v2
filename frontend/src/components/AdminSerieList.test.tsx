import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { AdminSerieList } from '@/components/AdminSerieList'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    delete: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)
const mockDelete = vi.mocked(apiClient.delete)

vi.spyOn(window, 'confirm').mockReturnValue(true)

const renderWithQueryClient = (component: React.ReactElement) => {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
})

describe('AdminSerieList', () => {
  it('renderiza lista de series con botón eliminar', async () => {
    mockGet.mockResolvedValue({
      items: [
        { id: 's1', name: 'Serie 1', poster: '/p1.jpg', year_start: 2023, year_end: 2024, genre: 'Drama' },
        { id: 's2', name: 'Serie 2', poster: '/p2.jpg', year_start: 2022, genre: 'Comedia' },
      ],
      total: 2,
      limit: 20,
      offset: 0,
    } as any)
    mockDelete.mockResolvedValue(undefined)

    renderWithQueryClient(<AdminSerieList limit={20} offset={0} onEdit={vi.fn()} onDelete={vi.fn()} />)

    await waitFor(() => {
      expect(screen.getByText('Serie 1')).toBeInTheDocument()
      expect(screen.getByText('Serie 2')).toBeInTheDocument()
    })

    expect(mockGet).toHaveBeenCalledWith(
      expect.stringContaining('/catalog/series')
    )
  })

  it('elimina una serie al hacer clic en eliminar', async () => {
    mockGet.mockResolvedValue({
      items: [{ id: 's1', name: 'Serie 1', poster: '/p1.jpg', year_start: 2023, genre: 'Drama' }],
      total: 1, limit: 20, offset: 0,
    } as any)
    mockDelete.mockResolvedValue(undefined)

    const onDelete = vi.fn()
    renderWithQueryClient(<AdminSerieList limit={20} offset={0} onEdit={vi.fn()} onDelete={onDelete} />)

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /eliminar/i })).toBeInTheDocument()
    })

    fireEvent.click(screen.getByRole('button', { name: /eliminar/i }))
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(onDelete).toHaveBeenCalledWith('s1', 'Serie 1')
  })

  it('muestra estado de carga', () => {
    mockGet.mockImplementation(() => new Promise(() => {}))

    renderWithQueryClient(<AdminSerieList limit={20} offset={0} onEdit={vi.fn()} onDelete={vi.fn()} />)

    expect(screen.getByText('Cargando series...')).toBeInTheDocument()
  })

  it('muestra estado vacío', async () => {
    mockGet.mockResolvedValue({
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
    } as any)

    renderWithQueryClient(<AdminSerieList limit={20} offset={0} onEdit={vi.fn()} onDelete={vi.fn()} />)

    await waitFor(() => {
      expect(screen.getByText('No hay series disponibles')).toBeInTheDocument()
    })
  })

  it('muestra error al fallar la carga', async () => {
    mockGet.mockRejectedValue(new Error('Network error'))

    renderWithQueryClient(<AdminSerieList limit={20} offset={0} onEdit={vi.fn()} onDelete={vi.fn()} />)

    await waitFor(() => {
      expect(screen.getByText('Error cargando series')).toBeInTheDocument()
    })
  })

  it('incluye query de búsqueda en la petición', async () => {
    mockGet.mockResolvedValue({
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
    } as any)

    renderWithQueryClient(<AdminSerieList limit={20} offset={0} query="test" onEdit={vi.fn()} onDelete={vi.fn()} />)

    await waitFor(() => {
      expect(mockGet).toHaveBeenCalledWith(
        expect.stringContaining('q=test')
      )
    })
  })

  it('incluye limit y offset en la petición', async () => {
    mockGet.mockResolvedValue({
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
    } as any)

    renderWithQueryClient(<AdminSerieList limit={10} offset={20} onEdit={vi.fn()} onDelete={vi.fn()} />)

    await waitFor(() => {
      expect(mockGet).toHaveBeenCalledWith(
        expect.stringContaining('limit=10')
      )
      expect(mockGet).toHaveBeenCalledWith(
        expect.stringContaining('offset=20')
      )
    })
  })
})