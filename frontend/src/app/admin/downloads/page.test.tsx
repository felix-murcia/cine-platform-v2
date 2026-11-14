import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { render, screen, cleanup, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import DownloadsPage from './page'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
}))

const mockGet = vi.mocked(apiClient.get)
const mockPost = vi.mocked(apiClient.post)

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <DownloadsPage />
    </QueryClientProvider>,
  )
}

afterEach(() => cleanup())

beforeEach(() => {
  vi.clearAllMocks()
  mockGet.mockResolvedValue([])
  mockPost.mockResolvedValue({})
})

describe('Admin /downloads (3 pestañas)', () => {
  it('renderiza las 3 pestañas: Buscar, Descargas, Optimización', () => {
    renderPage()
    expect(screen.getByRole('tab', { name: 'Buscar' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Descargas' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Optimización' })).toBeInTheDocument()
  })

  it('no renderiza pestañas eliminadas (Sincronizador, Historial)', () => {
    renderPage()
    expect(screen.queryByRole('tab', { name: 'Sincronizador' })).not.toBeInTheDocument()
    expect(screen.queryByRole('tab', { name: 'Historial' })).not.toBeInTheDocument()
  })

  it('la pestaña activa por defecto es Buscar', () => {
    renderPage()
    expect(screen.getByRole('tab', { name: 'Buscar' })).toHaveAttribute('aria-selected', 'true')
  })

  it('cambia la pestaña activa al hacer clic', () => {
    renderPage()
    fireEvent.click(screen.getByRole('tab', { name: 'Descargas' }))
    expect(screen.getByRole('tab', { name: 'Descargas' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('tab', { name: 'Buscar' })).toHaveAttribute('aria-selected', 'false')
  })

  it('usa useState para controlar la pestaña activa (persiste entre clics)', () => {
    renderPage()
    fireEvent.click(screen.getByRole('tab', { name: 'Optimización' }))
    expect(screen.getByRole('tab', { name: 'Optimización' })).toHaveAttribute('aria-selected', 'true')
    fireEvent.click(screen.getByRole('tab', { name: 'Buscar' }))
    expect(screen.getByRole('tab', { name: 'Buscar' })).toHaveAttribute('aria-selected', 'true')
  })
})
