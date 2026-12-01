import { readFileSync } from 'node:fs'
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
    delete: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)
const mockPost = vi.mocked(apiClient.post)
const mockDelete = vi.mocked(apiClient.delete)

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
  is_spain_spanish: true,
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
  is_spain_spanish: true,
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
  mockGet.mockResolvedValue([])
  mockPost.mockResolvedValue({ ok: true })
  mockDelete.mockResolvedValue({ ok: true })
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

const torrentToPurge = {
  id: 7,
  name: 'The Matrix 1999',
  hash: 'abc123',
  status: 'stopped',
  progress: 100,
  size_total: 1_800_000_000,
  size_downloaded: 1_800_000_000,
  rate_download: 0,
  eta: 0,
  category: 'Películas',
  download_dir: '/downloads/complete',
}

describe('DownloadsPage - eliminar descarga', () => {
  beforeEach(() => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) {
        return Promise.resolve([torrentToPurge])
      }
      return Promise.resolve([])
    })
  })

  it('no pide confirmacion y purga la descarga', async () => {
    mockDelete.mockResolvedValueOnce({
      ok: true,
      torrent_removed: true,
      files_removed: 1,
      jobs_cancelled: 0,
      jobs_removed: 2,
    })
    const confirmSpy = vi.spyOn(window, 'confirm')
    const spyInvalidate = vi.spyOn(queryClient, 'invalidateQueries')

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /descargas/i }))
    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
    })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Eliminar' }))
    })

    expect(confirmSpy).not.toHaveBeenCalled()
    expect(mockDelete).toHaveBeenCalledWith('/downloads/torrents/7')
    await waitFor(() => {
      expect(screen.getByText(/descarga eliminada/i)).toBeInTheDocument()
    })
    expect(spyInvalidate).toHaveBeenCalledWith({
      queryKey: ['optimizer-history-latest'],
    })
  })

describe('DownloadsPage - tabla resultados busqueda', () => {
  it('envuelve la tabla de resultados en un contenedor scrollable para móvil', async () => {
    mockPost.mockResolvedValueOnce([
      searchResultWithMagnet as any,
    ])

    const { container } = renderWithQueryClient(<DownloadsPage />)

    const input = screen.getByPlaceholderText(/buscar película/i)
    fireEvent.change(input, { target: { value: 'matrix' } })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))
    })

    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
    })

    // El contenedor de resultados debe existir y ser scrollable (wrapper móvil)
    const resultsWrapper = container.querySelector('div[class*="tableWrapper"]')
    expect(resultsWrapper).toBeInTheDocument()
  })
})

describe('DownloadsPage - pestaña Historial', () => {
    const historyEntry = {
      id: 'h1',
      job_id: '943061e4-5449-4b69-9649-837eeb8826a7',
      torrent_id: '1',
      torrent_name: 'Sinners (2025) [1080p] [WEBRip] [5.1] [YTS.MX]',
      movie_name: 'Sinners (2025) [1080p] [WEBRip] [5.1] [YTS.MX]',
      category: 'terror',
      status: 'completed',
      created_at: '2026-11-18T15:29:00',
      optimization_duration_seconds: 1420,
      compression_ratio: 62.5,
      original_size_bytes: 9000000000,
      file_size_bytes: 3420000000,
    }

    it('muestra todas las entradas del historial desde GET /optimization-history/', async () => {
      mockGet.mockImplementation((url: string) => {
        if (url === '/downloads/torrents') return Promise.resolve([])
        if (url === '/optimizer/jobs') return Promise.resolve([])
        if (url.startsWith('/downloads/categories')) return Promise.resolve([])
        if (url === '/optimization-history/') return Promise.resolve([historyEntry])
        return Promise.resolve([])
      })

      renderWithQueryClient(<DownloadsPage />)

      fireEvent.click(screen.getByRole('tab', { name: /historial/i }))
      await waitFor(() => {
        expect(screen.getByText('Sinners (2025) [1080p] [WEBRip] [5.1] [YTS.MX]')).toBeInTheDocument()
      })

      expect(mockGet).toHaveBeenCalledWith('/optimization-history/')
    })

    it('muestra varias entradas del historial', async () => {
      mockGet.mockImplementation((url: string) => {
        if (url === '/downloads/torrents') return Promise.resolve([])
        if (url === '/optimizer/jobs') return Promise.resolve([])
        if (url.startsWith('/downloads/categories')) return Promise.resolve([])
        if (url === '/optimization-history/') return Promise.resolve([historyEntry, { ...historyEntry, id: 'h2', status: 'error', error_message: 'ffmpeg fallo', torrent_name: 'The Matrix (1999) [1080p] [WEBRip]' }])
        return Promise.resolve([])
      })

      renderWithQueryClient(<DownloadsPage />)

      fireEvent.click(screen.getByRole('tab', { name: /historial/i }))
      await waitFor(() => {
        expect(screen.getByText('Sinners (2025) [1080p] [WEBRip] [5.1] [YTS.MX]')).toBeInTheDocument()
      })
      expect(screen.getByText('The Matrix (1999) [1080p] [WEBRip]')).toBeInTheDocument()
      expect(screen.getByText('Sinners (2025) [1080p] [WEBRip] [5.1] [YTS.MX]')).toBeInTheDocument()
    })

    it('muestra estado vacío cuando el historial no tiene entradas', async () => {
      mockGet.mockImplementation((url: string) => {
        if (url === '/downloads/torrents') return Promise.resolve([])
        if (url === '/optimizer/jobs') return Promise.resolve([])
        if (url.startsWith('/downloads/categories')) return Promise.resolve([])
        if (url === '/optimization-history/') return Promise.resolve([])
        return Promise.resolve([])
      })

      renderWithQueryClient(<DownloadsPage />)

      fireEvent.click(screen.getByRole('tab', { name: /historial/i }))
      await waitFor(() => {
        expect(screen.getByText('Sin historial')).toBeInTheDocument()
      })
    })
})

  it('no ofrece Eliminar mientras la descarga esta en curso', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) {
        return Promise.resolve([{ ...torrentToPurge, status: 'downloading' }])
      }
      return Promise.resolve([])
    })

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /descargas/i }))
    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
    })

    expect(screen.queryByRole('button', { name: 'Eliminar' })).toBeNull()
  })
  it('muestra el error del backend si la purga falla', async () => {
    mockDelete.mockRejectedValueOnce(new Error('API error 502: {"detail":"Transmission no disponible"}'))

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /descargas/i }))
    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
    })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Eliminar' }))
    })

    await waitFor(() => {
      expect(screen.getByText(/no se pudo eliminar la descarga/i)).toBeInTheDocument()
    })
  })
})

describe('DownloadsPage - pestaña Sincronizador', () => {
  it('muestra estado vacio cuando no hay peliculas', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({ items: [], total: 0, limit: 100, offset: 0 })
      }
      return Promise.resolve([])
    })

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /sincronizador/i }))
    await waitFor(() => {
      expect(screen.getByText('No se encontraron películas')).toBeInTheDocument()
    })
  })

  it('lista peliculas y sincroniza subtitulo por movie_id', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({
          items: [
            { id: '943061e4-5449-4b69-9649-837eeb8826a7', title: 'Sinners', year: 2025, path: '/media/movies/terror/Sinners.mp4' },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        })
      }
      return Promise.resolve([])
    })
    mockPost.mockResolvedValue({ success: true, synced_path: '/tmp/synced.vtt' })

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /sincronizador/i }))
    await waitFor(() => {
      expect(screen.getByText(/sincronizar/i)).toBeInTheDocument()
    })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /sincronizar/i }))
    })

    expect(mockPost).toHaveBeenCalledWith('/admin/subtitles/auto-sync', {
      movie_id: '943061e4-5449-4b69-9649-837eeb8826a7',
    })

    await waitFor(() => {
      expect(screen.getByText('Subtítulos sincronizados correctamente.')).toBeInTheDocument()
    })
  })

  it('renderiza el boton sincronizar debajo del titulo de la pelicula', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({
          items: [
            { id: '943061e4-5449-4b69-9649-837eeb8826a7', title: 'Sinners', year: 2025, path: '/media/movies/terror/Sinners.mp4' },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        })
      }
      return Promise.resolve([])
    })

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /sincronizador/i }))
    await waitFor(() => {
      expect(screen.getByText(/sincronizar/i)).toBeInTheDocument()
    })

    const title = screen.getByText('Sinners (2025)')
    const button = screen.getByRole('button', { name: /sincronizar/i })
    const titleScope = title.closest('div')!
    expect(titleScope).not.toContainElement(button)
  })

  it('filtra peliculas por nombre', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({
          items: [
            { id: '11111111-1111-1111-1111-111111111111', title: 'Sinners', year: 2025, path: '/media/a/Sinners.mp4' },
            { id: '22222222-2222-2222-2222-222222222222', title: 'Dune', year: 2021, path: '/media/b/Dune.mp4' },
          ],
          total: 2,
          limit: 100,
          offset: 0,
        })
      }
      return Promise.resolve([])
    })

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /sincronizador/i }))
    await waitFor(() => {
      expect(screen.getByText('Sinners (2025)')).toBeInTheDocument()
    })

    fireEvent.change(screen.getByPlaceholderText('Buscar película...'), { target: { value: 'dune' } })

    await waitFor(() => {
      expect(screen.queryByText('Sinners (2025)')).not.toBeInTheDocument()
      expect(screen.getByText('Dune (2021)')).toBeInTheDocument()
    })
  })

  it('pagina la lista de 20 en 20', async () => {
    const movies = Array.from({ length: 25 }, (_, i) => ({
      id: `33333333-3333-3333-3333-${String(i + 1).padStart(12, '0')}`,
      title: `Película ${i + 1}`,
      year: 2020,
      path: `/media/p/P${i + 1}.mp4`,
    }))

    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({ items: movies, total: 25, limit: 100, offset: 0 })
      }
      return Promise.resolve([])
    })

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /sincronizador/i }))
    await waitFor(() => {
      expect(screen.getAllByRole('button', { name: /sincronizar/i })).toHaveLength(20)
    })
    expect(screen.getByText('1 de 2')).toBeInTheDocument()

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }))
    })

    await waitFor(() => {
      expect(screen.getAllByRole('button', { name: /sincronizar/i })).toHaveLength(5)
      expect(screen.getByText('2 de 2')).toBeInTheDocument()
    })
  })

  it('muestra spinner al sincronizar y check verde al terminar', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({
          items: [
            { id: '943061e4-5449-4b69-9649-837eeb8826a7', title: 'Sinners', year: 2025, path: '/media/a/Sinners.mp4' },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        })
      }
      return Promise.resolve([])
    })
    let resolvePost: (value: { success: boolean }) => void = () => {}
    mockPost.mockImplementation(
      () => new Promise<{ success: boolean }>((resolve) => { resolvePost = resolve }),
    )

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /sincronizador/i }))
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /sincronizar/i })).toBeEnabled()
    })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /sincronizar/i }))
    })

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /sincronizar/i })).toBeDisabled()
      expect(screen.getByLabelText('Sincronizando')).toBeInTheDocument()
    })

    await act(async () => {
      resolvePost({ success: true })
    })

    await waitFor(() => {
      expect(screen.getByText('Subtítulos sincronizados correctamente.')).toBeInTheDocument()
    })
    await waitFor(() => {
      const btn = screen.getByRole('button', { name: /sincronizar/i })
      expect(btn).toBeEnabled()
      expect(screen.queryByLabelText('Sincronizando')).not.toBeInTheDocument()
    })
  })

  it('marca las películas sincronizadas según el servidor y tras sincronizar', async () => {
    const synced = ['m1']
    mockGet.mockImplementation((url: string) => {
      if (url === '/admin/subtitles/synced') return Promise.resolve({ movie_ids: [...synced] })
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({
          items: [
            { id: 'm1', title: 'Sinners', year: 2025 },
            { id: 'm2', title: 'Dune', year: 2021 },
          ],
          total: 2,
        })
      }
      return Promise.resolve([])
    })
    mockPost.mockImplementation(() => {
      synced.push('m2')
      return Promise.resolve({ success: true })
    })
    renderWithQueryClient(<DownloadsPage />)
    fireEvent.click(screen.getByRole('tab', { name: /sincronizador/i }))

    await screen.findByRole('img', { name: 'Sincronizada' })
    expect(screen.getAllByRole('img', { name: 'Sincronizada' })).toHaveLength(1)

    await act(async () => {
      fireEvent.click(screen.getAllByRole('button', { name: /sincronizar/i })[1])
    })

    await waitFor(() => {
      expect(screen.getAllByRole('img', { name: 'Sincronizada' })).toHaveLength(2)
    })
  })
})

describe('DownloadsPage - pestaña Subir .torrent', () => {
  it('muestra error cuando no hay archivo seleccionado', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({ items: [], total: 0, limit: 100, offset: 0 })
      }
      return Promise.resolve([])
    })

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /subir .torrent/i }))
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

    await waitFor(() => {
      expect(screen.getByText('Por favor selecciona un archivo .torrent')).toBeInTheDocument()
    })
    expect(mockPost).not.toHaveBeenCalled()
  })

  it('sube un archivo .torrent via POST /downloads/torrents con torrent_content', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({ items: [], total: 0, limit: 100, offset: 0 })
      }
      return Promise.resolve([])
    })
    mockPost.mockResolvedValue({ id: 99, name: 'test.torrent', hash: '', status: 'downloading', category: 'Películas', download_dir: null })
    const file = new File(['dHJhbnNfdGVzdA=='], 'test.torrent', { type: 'application/x-bittorrent' })
    Object.defineProperty(file, 'arrayBuffer', { value: async () => new Uint8Array([100, 57, 55]).buffer })

    const { container } = renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /subir .torrent/i }))
    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement
    fireEvent.change(fileInput, { target: { files: [file] } })
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }))

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith('/downloads/torrents', {
        torrent_content: expect.any(String),
        category: 'Películas',
      })
    })
    await waitFor(() => {
      expect(screen.getByText(/descarga iniciada/i)).toBeInTheDocument()
    })
  })
})

describe('DownloadsPage - pestaña URL directa', () => {
  it('muestra error cuando la URL esta vacia y no llama al backend', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({ items: [], total: 0, limit: 100, offset: 0 })
      }
      return Promise.resolve([])
    })
    mockPost.mockResolvedValue({})

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /buscar película/i }))
    fireEvent.click(screen.getByRole('tab', { name: /url directa/i }))
    fireEvent.click(screen.getByRole('button', { name: 'Descargar' }))

    await waitFor(() => {
      expect(screen.getByText('Por favor, introduce una URL de torrent')).toBeInTheDocument()
    })
    expect(mockPost).not.toHaveBeenCalled()
  })

  it('muestra error cuando la URL no es magnet ni http', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({ items: [], total: 0, limit: 100, offset: 0 })
      }
      return Promise.resolve([])
    })

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /buscar película/i }))
    fireEvent.click(screen.getByRole('tab', { name: /url directa/i }))
    fireEvent.change(screen.getByPlaceholderText('Pegar URL magnet o torrent...'), { target: { value: 'ftp://invalid' } })
    fireEvent.click(screen.getByRole('button', { name: 'Descargar' }))

    await waitFor(() => {
      expect(screen.getByText('La URL debe ser magnet: o http(s)://')).toBeInTheDocument()
    })
    expect(mockPost).not.toHaveBeenCalled()
  })

  it('descarga un magnet via POST /downloads/torrents', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.startsWith('/downloads/torrents')) return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url.startsWith('/catalog/movies/filter')) {
        return Promise.resolve({ items: [], total: 0, limit: 100, offset: 0 })
      }
      return Promise.resolve([])
    })
    mockPost.mockResolvedValue({ id: 99, name: 'magnet:?xt=urn:btih:abc123', hash: '', status: 'downloading', category: 'Películas', download_dir: null })

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /buscar película/i }))
    fireEvent.click(screen.getByRole('tab', { name: /url directa/i }))
    fireEvent.change(screen.getByPlaceholderText('Pegar URL magnet o torrent...'), { target: { value: 'magnet:?xt=urn:btih:abc123' } })
    fireEvent.click(screen.getByRole('button', { name: 'Descargar' }))

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith('/downloads/torrents', {
        source: 'magnet:?xt=urn:btih:abc123',
        category: 'Películas',
      })
    })
    await waitFor(() => {
      expect(screen.getByText(/descarga iniciada/i)).toBeInTheDocument()
    })
  })
})

describe('DownloadsPage - pestaña Optimizaciones', () => {
  it('abre el modal de optimización al pulsar + Optimizar archivo con la última descarga completada', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === '/downloads/torrents') return Promise.resolve([{ ...torrentToPurge, status: 'completed', progress: 100, size_total: 1_800_000_000, size_downloaded: 1_800_000_000 }])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url === '/optimizer/optimize-torrent/gpu-status') return Promise.resolve({ gpu_available: false, success: true })
      if (url === '/optimization-history/') return Promise.resolve([])
      return Promise.resolve([])
    })

    renderWithQueryClient(<DownloadsPage />)

    await waitFor(() => {
      expect(queryClient.getQueryData(['downloads'])).not.toBeNull()
    })
    fireEvent.click(screen.getByRole('tab', { name: /optimizaciones/i }))
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^optimizar archivo$/i }))
    })

    await waitFor(() => {
      expect(screen.getByText(/optimizar torrent/i)).toBeInTheDocument()
    })
    expect(screen.getByText(/The Matrix 1999/)).toBeInTheDocument()
  })

  it('abre el modal de optimización al pulsar + Optimizar archivo sin descargas optimizables', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === '/downloads/torrents') return Promise.resolve([])
      if (url === '/optimizer/jobs') return Promise.resolve([])
      if (url === '/optimizer/optimize-torrent/gpu-status') return Promise.resolve({ gpu_available: false, success: true })
      if (url === '/optimization-history/') return Promise.resolve([])
      return Promise.resolve([])
    })

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /optimizaciones/i }))
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^optimizar archivo$/i }))
    })

    // Debe abrir el modal de optimización (patrón legacy), no el banner de error
    await waitFor(() => {
      expect(screen.getByText('Optimizar Archivo')).toBeInTheDocument()
    })
    expect(screen.queryByText('No hay descargas completadas para optimizar.')).not.toBeInTheDocument()
  })

  it('invalora el catalogo tras cerrar una optimizacion completada', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === '/downloads/torrents') return Promise.resolve([{ ...torrentToPurge, status: 'completed', progress: 100, size_total: 1_800_000_000, size_downloaded: 1_800_000_000 }])
      if (url === '/optimizer/jobs') return Promise.resolve([
        {
          id: 'job-1',
          movie_id: '943061e4-5449-4b69-9649-837eeb8826a7',
          filename: 'The Matrix 1999 [1080p] [BluRay]',
          status: 'completed',
          profile: 'balanced',
          progress: 100,
        },
      ])
      if (url === '/optimizer/optimize-torrent/gpu-status') return Promise.resolve({ gpu_available: false, success: true })
      if (url === '/optimization-history/') return Promise.resolve([])
      return Promise.resolve([])
    })
    const spyInvalidate = vi.spyOn(queryClient, 'invalidateQueries')

    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /optimizaciones/i }))
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /cerrar/i })).toBeInTheDocument()
    })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /cerrar/i }))
    })

    await waitFor(() => {
      expect(spyInvalidate).toHaveBeenCalledWith({ queryKey: ['catalog-sync-movies'] })
    })
  })
})

describe('DownloadsPage - reintentar optimización', () => {
  it('reintenta por API un trabajo sin torrent', async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === '/optimizer/jobs') {
        return Promise.resolve([
          { id: 'j1', filename: 'peli.mkv', status: 'failed', progress: 0, profile: 'balanced', torrent_id: null },
        ])
      }
      return Promise.resolve([])
    })

    renderWithQueryClient(<DownloadsPage />)
    fireEvent.click(screen.getByRole('tab', { name: /optimizaciones/i }))
    const boton = await screen.findByRole('button', { name: /reintentar optimización/i })
    await act(async () => {
      fireEvent.click(boton)
    })

    expect(mockPost).toHaveBeenCalledWith('/optimizer/retry/j1')
  })
})

describe('DownloadsPage - resultados en móvil (hallazgo 111)', () => {
  it('cada dato de la pantalla real lleva su etiqueta', async () => {
    mockPost.mockResolvedValueOnce([searchResultWithMagnet as any])
    renderWithQueryClient(<DownloadsPage />)
    fireEvent.change(screen.getByPlaceholderText(/buscar película/i), { target: { value: 'matrix' } })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))
    })

    const row = (await screen.findByText('The Matrix 1999')).closest('tr') as HTMLElement

    expect(Array.from(row.querySelectorAll('td[data-label]'), (td) => td.getAttribute('data-label'))).toEqual([
      'Indexer', 'Seeders', 'Leechers', 'Tamaño',
    ])
  })
})

describe('DownloadsPage - filtro español y aviso de descarga (112, 113)', () => {
  async function buscar(results: object[]) {
    mockPost.mockResolvedValueOnce(results as any)
    renderWithQueryClient(<DownloadsPage />)
    fireEvent.change(screen.getByPlaceholderText(/buscar película/i), { target: { value: 'dune' } })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))
    })
  }

  it('solo muestra los resultados que la API marca como español de España', async () => {
    await buscar([
      { ...searchResultWithMagnet, guid: 'es', title: 'Dune ES', is_spain_spanish: true },
      { ...searchResultWithMagnet, guid: 'la', title: 'Dune LAT', language: 'Latino', is_spain_spanish: false },
    ])

    fireEvent.click(await screen.findByRole('checkbox', { name: /solo.*español/i }))

    expect(screen.getByText('Dune ES')).toBeInTheDocument()
    expect(screen.queryByText('Dune LAT')).not.toBeInTheDocument()
  })

  it('el aviso de la descarga es una notificación flotante', async () => {
    await buscar([{ ...searchResultWithMagnet, is_spain_spanish: true }])
    await act(async () => {
      fireEvent.click(await screen.findByRole('button', { name: /^descargar$/i }))
    })

    const aviso = screen.getByText(/descarga iniciada/i)
    expect(aviso).toHaveAttribute('role', 'status')
    expect(aviso.className).toContain('downloadToast')

    const css = readFileSync('src/app/admin/downloads/page.module.css', 'utf8')
    expect(css).toMatch(/\.downloadToast\s*\{[^}]*position: fixed/)
  })
})

describe('estilos de los resultados en móvil (hallazgo 110)', () => {
  it('por debajo de 768px la tabla se apila y no desplaza en horizontal', () => {
    const css = readFileSync('src/app/admin/downloads/page.module.css', 'utf8')
    const block = css.slice(css.indexOf('/* ── RESULTADOS COMO TARJETAS'))

    expect(block).toMatch(/@media \(max-width: 768px\)/)
    expect(block).toMatch(/\.resultsTable\s*\{[^}]*min-width: 0/)
    expect(block).toContain('content: attr(data-label)')
  })
})

describe('DownloadsPage - tamaños en GB (hallazgo 115)', () => {
  it('los resultados de búsqueda muestran el tamaño en GB', async () => {
    mockPost.mockResolvedValueOnce([searchResultWithMagnet as any])
    renderWithQueryClient(<DownloadsPage />)
    fireEvent.change(screen.getByPlaceholderText(/buscar película/i), { target: { value: 'matrix' } })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))
    })

    expect(await screen.findByText('1.7 GB')).toBeInTheDocument()
    expect(screen.queryByText(/\d MB$/)).not.toBeInTheDocument()
  })
})

describe('DownloadsPage - diseño de la pestaña Buscar (hallazgo 116)', () => {
  const filtro = () => screen.getByRole('checkbox', { name: /solo.*español/i })

  it('el filtro de español viene desactivado', () => {
    renderWithQueryClient(<DownloadsPage />)

    expect(filtro()).not.toBeChecked()
  })

  it('al activar el filtro se actualiza el número de resultados', async () => {
    mockPost.mockResolvedValueOnce([
      { ...searchResultWithMagnet, guid: 'es', is_spain_spanish: true },
      { ...searchResultWithMagnet, guid: 'en', is_spain_spanish: false },
    ] as any)
    renderWithQueryClient(<DownloadsPage />)
    fireEvent.change(screen.getByPlaceholderText(/buscar película/i), { target: { value: 'matrix' } })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))
    })
    expect(screen.getByText('2 resultado(s) encontrado(s).')).toBeInTheDocument()

    fireEvent.click(filtro())

    expect(screen.getByText('1 resultado(s) encontrado(s).')).toBeInTheDocument()
  })

  it('en móvil los modos y el campo de búsqueda no se apilan', () => {
    const css = readFileSync('src/app/admin/downloads/page.module.css', 'utf8')

    expect(css).toMatch(/\.searchTabs\s*\{[^}]*grid-template-columns: repeat\(3, 1fr\)/)
    expect(css).not.toMatch(/\.search(Tabs|InputGroup)\s*\{[^}]*flex-direction: column/)
  })
})

describe('DownloadsPage - botones de Optimizaciones (hallazgo 117)', () => {
  const abrirPestana = async () => {
    renderWithQueryClient(<DownloadsPage />)
    await act(async () => {
      fireEvent.click(screen.getByRole('tab', { name: /optimizaciones/i }))
    })
  }
  const consultas = () => mockGet.mock.calls.filter(([url]) => url === '/optimizer/jobs').length

  it('«Actualizar» vuelve a pedir la lista de optimizaciones', async () => {
    await abrirPestana()
    const antes = consultas()

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^actualizar$/i }))
    })

    expect(consultas()).toBeGreaterThan(antes)
  })

  it('en móvil los botones van en fila, no apilados', () => {
    const css = readFileSync('src/app/admin/downloads/page.module.css', 'utf8')

    expect(css).toMatch(/\.optToolbar\s*\{[^}]*display: flex/)
    expect(css).not.toMatch(/\.opt(Toolbar|Actions)\s*\{[^}]*flex-direction: column/)
  })
})

describe('DownloadsPage - barra del Sincronizador (hallazgo 119)', () => {
  it('usa la barra de búsqueda destacada y un «Actualizar» con aspecto activo', async () => {
    renderWithQueryClient(<DownloadsPage />)
    await act(async () => {
      fireEvent.click(screen.getByRole('tab', { name: /sincronizador/i }))
    })

    const campo = screen.getByRole('searchbox', { name: /buscar película/i })
    expect(campo.parentElement?.className).toContain('searchField')
    const boton = screen.getByRole('button', { name: /^actualizar$/i })
    expect(boton.className).toContain('optBtn')
    expect(boton).toBeEnabled()
  })
})

describe('DownloadsPage - «Actualizar» de Descargas (hallazgo 120)', () => {
  it('tiene el estilo de las otras pestañas y vuelve a pedir las descargas', async () => {
    renderWithQueryClient(<DownloadsPage />)
    await act(async () => {
      fireEvent.click(screen.getByRole('tab', { name: /^descargas/i }))
    })
    const consultas = () => mockGet.mock.calls.filter(([url]) => url === '/downloads/torrents').length
    const antes = consultas()
    const boton = screen.getByRole('button', { name: /^actualizar$/i })
    expect(boton.className).toContain('optBtn')

    await act(async () => {
      fireEvent.click(boton)
    })

    expect(consultas()).toBeGreaterThan(antes)
  })
})

describe('DownloadsPage - «Actualizar» del Historial (hallazgo 121)', () => {
  it('tiene el estilo de las otras pestañas y vuelve a pedir el historial', async () => {
    renderWithQueryClient(<DownloadsPage />)
    await act(async () => {
      fireEvent.click(screen.getByRole('tab', { name: /historial/i }))
    })
    const consultas = () => mockGet.mock.calls.filter(([url]) => url === '/optimization-history/').length
    const antes = consultas()
    const boton = screen.getByRole('button', { name: /^actualizar$/i })
    expect(boton.className).toContain('optBtn')

    await act(async () => {
      fireEvent.click(boton)
    })

    expect(consultas()).toBeGreaterThan(antes)
  })
})

describe('DownloadsPage - refresco al optimizar un archivo (hallazgo 118)', () => {
  it('vuelve a pedir la lista de optimizaciones al iniciar una', async () => {
    const invalidar = vi.spyOn(queryClient, 'invalidateQueries')
    renderWithQueryClient(<DownloadsPage />)

    fireEvent.click(screen.getByRole('tab', { name: /optimizaciones/i }))
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /^optimizar archivo$/i }))
    })
    fireEvent.change(screen.getByPlaceholderText('/ruta/absoluta/al/archivo.mkv'), {
      target: { value: '/a.mkv' },
    })
    fireEvent.change(screen.getByPlaceholderText('/ruta/absoluta/de/salida.mkv'), {
      target: { value: '/b.mkv' },
    })
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /iniciar optimización/i }))
    })

    expect(invalidar).toHaveBeenCalledWith({ queryKey: ['optimization-jobs'] })
    invalidar.mockRestore()
  })
})

describe('DownloadsPage - botón de cada fila del Sincronizador (hallazgo 129)', () => {
  it('tiene el estilo de las otras pestañas, con icono en vez de emoji', async () => {
    mockGet.mockImplementation((url: string) =>
      Promise.resolve(
        url.startsWith('/catalog/movies/filter')
          ? { items: [{ id: 'm1', title: 'Sinners', year: 2025 }], total: 1, limit: 100, offset: 0 }
          : [],
      ),
    )
    renderWithQueryClient(<DownloadsPage />)
    fireEvent.click(screen.getByRole('tab', { name: /sincronizador/i }))

    const boton = await screen.findByRole('button', { name: /sincronizar subtítulos/i })

    expect(boton.className).toContain('optBtn')
    expect(boton.querySelector('svg')).not.toBeNull()
    expect(boton.textContent).toBe('Sincronizar Subtítulos')
  })
})

describe('DownloadsPage - cards del Historial (hallazgo 130)', () => {
  const abrir = async (entrada: object) => {
    mockGet.mockImplementation((url: string) =>
      Promise.resolve(url === '/optimization-history/' ? [entrada] : []),
    )
    renderWithQueryClient(<DownloadsPage />)
    fireEvent.click(screen.getByRole('tab', { name: /historial/i }))
    return screen.findByText('Sinners')
  }
  const etiquetas = () => screen.queryAllByRole('term').map((t) => t.textContent)

  it('siguen el diseño de Optimizaciones y etiquetan cada dato', async () => {
    const titulo = await abrir({
      id: 'h1', torrent_name: 'Sinners', status: 'error', error_message: 'ffmpeg falló',
      category: 'terror', created_at: '2026-11-18T15:29:00', optimization_duration_seconds: 1420,
      compression_ratio: 62.5, original_size_bytes: 9000000000, file_size_bytes: 3420000000,
    })

    expect(titulo.className).toContain('dlOptTitle')
    expect(titulo.closest('[class*="dlOptimizationCard"]')).not.toBeNull()
    expect(screen.getByText('Error').className).toContain('dlOptStatus')
    expect(etiquetas()).toEqual(['Categoría', 'Fecha', 'Duración', 'Reducción', 'Tamaño'])
    expect(screen.getByText('62.5% menos').tagName).toBe('DD')
    const error = screen.getByText('ffmpeg falló')
    expect(error.className).toContain('dlOptError')
    expect(error.querySelector('svg')).not.toBeNull()
  })

  it('no deja hueco para los datos que faltan', async () => {
    await abrir({ id: 'h2', torrent_name: 'Sinners', status: 'completed', category: 'terror' })

    expect(etiquetas()).toEqual(['Categoría'])
  })
})

describe('estado arriba a la derecha en todas las cards (hallazgo 132)', () => {
  it.each([
    ['src/app/admin/downloads/page.module.css', 'dlDownloadHeader'],
    ['src/app/admin/downloads/page.module.css', 'dlOptHeader'],
    ['src/app/admin/manage/page.module.css', 'jobCardHeader'],
  ])('%s: .%s no baja el estado de línea, tampoco en móvil', (ruta, clase) => {
    const css = readFileSync(ruta, 'utf8')
    const reglas = css.match(new RegExp(`\\.${clase}\\s*\\{[^}]*\\}`, 'g')) ?? []

    expect(reglas[0]).toMatch(/flex-wrap: nowrap/)
    expect(reglas[0]).toMatch(/align-items: flex-start/)
    expect(reglas.join()).not.toMatch(/flex-direction: column|flex-wrap: wrap/)
  })
})

describe('DownloadsPage - botones de cada descarga (hallazgo 131)', () => {
  const abrir = async (status: string) => {
    mockGet.mockImplementation((url: string) =>
      Promise.resolve(url === '/downloads/torrents' ? [{ ...torrentToPurge, status }] : []),
    )
    renderWithQueryClient(<DownloadsPage />)
    fireEvent.click(screen.getByRole('tab', { name: /^descargas/i }))
    await screen.findByText('The Matrix 1999')
  }

  it('mientras está activa solo se ofrece «Pausar», sin «Eliminar»', async () => {
    await abrir('seeding')

    const pausar = screen.getByRole('button', { name: 'Pausar' })
    expect(pausar.textContent).toBe('Pausar')
    expect(pausar.className).toContain('optBtn')
    expect(pausar.className).not.toContain('optBtnWarn')
    expect(screen.queryByRole('button', { name: 'Eliminar' })).toBeNull()
  })

  it('en pausa, «Reanudar» es naranja y «Eliminar» aparece detrás de él', async () => {
    await abrir('stopped')

    const reanudar = screen.getByRole('button', { name: 'Reanudar' })
    expect(reanudar.textContent).toBe('Reanudar')
    expect(reanudar.className).toContain('optBtnWarn')
    const eliminar = screen.getByRole('button', { name: 'Eliminar' })
    expect(eliminar).toBeEnabled()
    expect(reanudar.compareDocumentPosition(eliminar) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  })
})

describe('color del estado en Descargas (hallazgo 133)', () => {
  it.each([
    ['seeding', 'Compartiendo', 'toneOk'],
    ['downloading', 'Descargando', 'toneInfo'],
    ['stopped', 'Detenido', 'toneWarn'],
  ])('%s usa la regla común', async (status, texto, tono) => {
    mockGet.mockImplementation((url: string) =>
      Promise.resolve(url === '/downloads/torrents' ? [{ ...torrentToPurge, status }] : []),
    )
    renderWithQueryClient(<DownloadsPage />)
    fireEvent.click(screen.getByRole('tab', { name: /^descargas/i }))

    expect((await screen.findByText(texto)).className).toContain(tono)
  })
})
