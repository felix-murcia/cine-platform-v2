import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { DownloadsTab } from './DownloadsTab'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
}))

const mockGet = vi.mocked(apiClient.get)
const mockPost = vi.mocked(apiClient.post)
const mockDelete = vi.mocked(apiClient.delete)

function renderDownloads() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <DownloadsTab />
    </QueryClientProvider>,
  )
}

afterEach(() => {
  vi.clearAllMocks()
})

describe('DownloadsTab (pestaña Descargas)', () => {
  beforeEach(() => {
    mockGet.mockResolvedValue([])
  })

  it('llama a GET /downloads/torrents?status=all al montar', async () => {
    renderDownloads()
    await (new Promise((r) => setTimeout(r, 50)) as unknown as void)
    expect(
      mockGet.mock.calls.some(([p]) => String(p) === '/downloads/torrents?status=all')
    ).toBe(true)
  })

  it('muestra tabla con nombre, estado, progreso, velocidad, seeders y acciones', async () => {
    mockGet.mockResolvedValue([
      {
        id: 1,
        name: 'The Matrix 1999',
        status: 'downloading',
        progress: 45,
        rate_download: 1_500_000,
        seeders: 8,
      },
    ])
    renderDownloads()
    await waitFor(() => expect(screen.getByText('The Matrix 1999')).toBeInTheDocument())
    expect(screen.getByText('Descargando')).toBeInTheDocument()
    expect(screen.getByText('45%')).toBeInTheDocument()
    expect(screen.getByText('1.4 MB/s')).toBeInTheDocument()
    expect(screen.getByText('8')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /detener/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /iniciar/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /eliminar/i })).toBeInTheDocument()
  })

  it('el botón Detener llama a POST /downloads/torrents/{id}/stop', async () => {
    mockGet.mockResolvedValue([
      { id: 1, name: 'x', status: 'downloading', progress: 45, rate_download: 0, seeders: 0 },
    ])
    renderDownloads()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /detener/i })).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: /detener/i }))
    await waitFor(() => {
      expect(
        mockPost.mock.calls.some(([p]) => String(p) === '/downloads/torrents/1/stop')
      ).toBe(true)
    })
  })

  it('el botón Iniciar llama a POST /downloads/torrents/{id}/start', async () => {
    mockGet.mockResolvedValue([
      { id: 1, name: 'x', status: 'downloading', progress: 45, rate_download: 0, seeders: 0 },
    ])
    renderDownloads()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /iniciar/i })).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: /iniciar/i }))
    await waitFor(() => {
      expect(
        mockPost.mock.calls.some(([p]) => String(p) === '/downloads/torrents/1/start')
      ).toBe(true)
    })
  })

  it('el botón Eliminar llama a DELETE /downloads/torrents/{id} cuando la descarga está pausada', async () => {
    mockGet.mockResolvedValue([
      { id: 1, name: 'x', status: 'stopped', progress: 45, rate_download: 0, seeders: 0 },
    ])
    renderDownloads()
    const btn = await screen.findByRole('button', { name: /eliminar/i })
    expect(btn).not.toBeDisabled()
    fireEvent.click(btn)
    await waitFor(() => {
      expect(
        mockDelete.mock.calls.some(([p]) => String(p) === '/downloads/torrents/1')
      ).toBe(true)
    })
  })

  it('el botón Eliminar está deshabilitado mientras la descarga está en curso', async () => {
    mockGet.mockResolvedValue([
      { id: 1, name: 'x', status: 'downloading', progress: 45, rate_download: 0, seeders: 0 },
    ])
    renderDownloads()
    const btn = await screen.findByRole('button', { name: /eliminar/i })
    expect(btn).toBeDisabled()
  })
})
