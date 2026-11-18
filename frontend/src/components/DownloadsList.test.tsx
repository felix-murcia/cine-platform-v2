import { describe, it, expect, vi, beforeEach } from 'vitest'
import React from 'react'
import { render, screen, waitFor, fireEvent, act, renderHook } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { DownloadsList, useAddTorrent } from '@/components/DownloadsList'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    delete: vi.fn(),
    post: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)
const mockDelete = vi.mocked(apiClient.delete)
const mockPost = vi.mocked(apiClient.post)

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

describe('DownloadsList', () => {
  it('renderiza lista de descargas de Transmission', async () => {
    mockGet.mockResolvedValue([
      {
        id: 1,
        name: 'The Matrix 1999',
        hash: 'abc123',
        status: 'downloading',
        progress: 58,
        size_when_done: 1400,
        downloaded_ever: 800,
        rate_download: 2400,
        eta: 720,
        category: 'Películas',
        download_dir: '/downloads',
      },
      {
        id: 2,
        name: 'Inception 2010',
        hash: 'def456',
        status: 'completed',
        progress: 100,
        size_when_done: 2100,
        downloaded_ever: 2100,
        rate_download: 0,
        eta: 0,
        category: 'Películas',
        download_dir: '/downloads',
      },
    ] as any)

    renderWithQueryClient(<DownloadsList />)

    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
      expect(screen.getByText('Inception 2010')).toBeInTheDocument()
      expect(screen.getByText(/58%/)).toBeInTheDocument()
      expect(screen.getByText(/100%/)).toBeInTheDocument()
    })

    expect(mockGet).toHaveBeenCalledWith('/downloads/torrents')
  })

  it('muestra estado vacío cuando no hay descargas', async () => {
    mockGet.mockResolvedValue([] as any)

    renderWithQueryClient(<DownloadsList />)

    await waitFor(() => {
      expect(screen.getByText(/no hay descargas activas/i)).toBeInTheDocument()
    })
  })

  it('elimina una descarga pausada al hacer clic en eliminar', async () => {
    mockGet.mockResolvedValue([
      { id: 1, name: 'The Matrix 1999', status: 'stopped', progress: 58 },
    ] as any)
    mockDelete.mockResolvedValue({ ok: true })

    renderWithQueryClient(<DownloadsList />)

    const btn = await screen.findByRole('button', { name: /eliminar/i })
    expect(btn).not.toBeDisabled()
    await act(async () => {
      fireEvent.click(btn)
    })
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(mockDelete).toHaveBeenCalledWith('/downloads/torrents/1')
  })

  it('deshabilita eliminar mientras la descarga está en curso', async () => {
    mockGet.mockResolvedValue([
      { id: 1, name: 'The Matrix 1999', status: 'downloading', progress: 58 },
    ] as any)

    renderWithQueryClient(<DownloadsList />)

    const btn = await screen.findByRole('button', { name: /eliminar/i })
    expect(btn).toBeDisabled()
  })

  it('muestra estado de carga', () => {
    mockGet.mockImplementation(() => new Promise(() => {}))

    renderWithQueryClient(<DownloadsList />)

    expect(screen.getByText('Cargando descargas...')).toBeInTheDocument()
  })

  it('muestra error al fallar la carga', async () => {
    mockGet.mockImplementation(() => Promise.reject(new Error('Network error')))

    renderWithQueryClient(<DownloadsList />)

    // Dar tiempo al event loop para que React Query procese el rechazo
    // y transite a estado error (isLoading=false, error poblado).
    await new Promise((resolve) => setTimeout(resolve, 0))

    await waitFor(() => {
      expect(screen.getByText('Error cargando descargas')).toBeInTheDocument()
    })
  })
})

describe('useAddTorrent', () => {
  beforeEach(() => {
    vi.spyOn(queryClient, 'invalidateQueries').mockClear()
  })

  it('llama a POST /downloads/torrents e invalida la query [downloads] al tener éxito', async () => {
    mockPost.mockResolvedValue({ id: 1, name: 'The Matrix 1999' })

    const wrapper = ({ children }: { children: React.ReactNode }) => (
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    )

    const { result } = renderHook(() => useAddTorrent(), { wrapper })

    await act(async () => {
      await result.current.mutateAsync({
        source: 'magnet:?xt=urn:btih:abc123',
        category: 'Películas',
      })
    })

    expect(mockPost).toHaveBeenCalledWith('/downloads/torrents', {
      source: 'magnet:?xt=urn:btih:abc123',
      category: 'Películas',
    })
    expect(queryClient.invalidateQueries).toHaveBeenCalledWith({
      queryKey: ['downloads'],
    })
  })

  it('no invalida la query si la mutación falla', async () => {
    mockPost.mockRejectedValue(new Error('API error 502: ...'))

    const wrapper = ({ children }: { children: React.ReactNode }) => (
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    )

    const { result } = renderHook(() => useAddTorrent(), { wrapper })

    await expect(
      result.current.mutateAsync({
        source: 'magnet:?xt=urn:btih:abc123',
        category: 'Películas',
      }),
    ).rejects.toThrow()

    expect(queryClient.invalidateQueries).not.toHaveBeenCalled()
  })
})
