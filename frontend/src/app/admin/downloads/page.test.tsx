import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent, act } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import DownloadsPage from './page'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)
const mockPost = vi.mocked(apiClient.post)

const renderWithQueryClient = (component: React.ReactElement) => {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  )
}

const searchResultWithMagnet = {
  guid: 'guid-1',
  title: 'The Matrix 1999',
  indexer: 'prowlarr',
  size: 1_800_000_000,
  seeders: 42,
  leechers: 5,
  magnet_url: 'magnet:?xt=urn:btih:abc123',
  torrent_url: null,
  language: null,
}

const searchResultWithTorrentOnly = {
  guid: 'guid-2',
  title: 'Inception 2010',
  indexer: 'jackett',
  size: 2_200_000_000,
  seeders: 10,
  leechers: 2,
  magnet_url: null,
  torrent_url: 'http://example.com/inception.torrent',
  language: null,
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
  mockGet.mockResolvedValue([])
  mockPost.mockResolvedValue({ ok: true })
})

describe('DownloadsPage - boton descargar', () => {
  it('llama a POST /downloads/torrents con magnet_url cuando existe', async () => {
    mockPost.mockResolvedValueOnce([
      searchResultWithMagnet as any,
    ])

    renderWithQueryClient(<DownloadsPage />)

    // Ejecutar búsqueda para poblar resultados
    const input = screen.getByPlaceholderText(/buscar película/i)
    fireEvent.change(input, { target: { value: 'matrix' } })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))
    })

    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
    })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^descargar$/i }))
    })

    expect(mockPost).toHaveBeenCalledWith('/downloads/torrents', {
      source: 'magnet:?xt=urn:btih:abc123',
      category: 'Películas',
    })
  })

  it('llama a POST /downloads/torrents con torrent_url cuando magnet_url es null', async () => {
    mockPost.mockResolvedValueOnce([
      searchResultWithTorrentOnly as any,
    ])

    renderWithQueryClient(<DownloadsPage />)

    const input = screen.getByPlaceholderText(/buscar película/i)
    fireEvent.change(input, { target: { value: 'inception' } })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))
    })

    await waitFor(() => {
      expect(screen.getByText('Inception 2010')).toBeInTheDocument()
    })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^descargar$/i }))
    })

    expect(mockPost).toHaveBeenCalledWith('/downloads/torrents', {
      source: 'http://example.com/inception.torrent',
      category: 'Películas',
    })
  })

  it('muestra exito en el area de status cuando la descarga inicia', async () => {
    mockPost.mockResolvedValueOnce([
      searchResultWithMagnet as any,
    ])

    renderWithQueryClient(<DownloadsPage />)

    const input = screen.getByPlaceholderText(/buscar película/i)
    fireEvent.change(input, { target: { value: 'matrix' } })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))
    })

    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
    })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^descargar$/i }))
    })

    await waitFor(() => {
      expect(screen.getByText(/descarga iniciada/i)).toBeInTheDocument()
    })
  })

  it('deshabilita el boton cuando no hay source disponible', async () => {
    mockPost.mockResolvedValueOnce([
      {
        ...searchResultWithMagnet,
        magnet_url: null,
        torrent_url: null,
      } as any,
    ])

    renderWithQueryClient(<DownloadsPage />)

    const input = screen.getByPlaceholderText(/buscar película/i)
    fireEvent.change(input, { target: { value: 'matrix' } })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))
    })

    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
    })

    const btn = screen.getByRole('button', { name: /^descargar$/i })
    expect(btn).toBeDisabled()
  })

  it('invalida la lista de descargas tras iniciar una descarga', async () => {
    mockPost.mockResolvedValueOnce([
      searchResultWithMagnet as any,
    ])
    const spyInvalidate = vi.spyOn(queryClient, 'invalidateQueries')

    renderWithQueryClient(<DownloadsPage />)

    const input = screen.getByPlaceholderText(/buscar película/i)
    fireEvent.change(input, { target: { value: 'matrix' } })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))
    })

    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
    })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^descargar$/i }))
    })

    await waitFor(() => {
      expect(screen.getByText(/descarga iniciada/i)).toBeInTheDocument()
    })

    expect(spyInvalidate).toHaveBeenCalledWith({ queryKey: ['downloads'] })
  })
})
