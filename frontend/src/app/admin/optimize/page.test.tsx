import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import OptimizePage from './page'
import styles from './page.module.css'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)
const mockPost = vi.mocked(apiClient.post)

const PROFILES = {
  ultra_fast: { name: 'ultra_fast', description: 'Móvil/3G - 360p', preset: 'veryfast', video_bitrate: '500k', audio_bitrate: '96k', resolution: '640:360', maxrate: '750k' },
  fast: { name: 'fast', description: 'Tablet/4G - 480p', preset: 'veryfast', video_bitrate: '1000k', audio_bitrate: '128k', resolution: '854:480', maxrate: '1500k' },
  balanced: { name: 'balanced', description: 'WiFi - 720p', preset: 'medium', video_bitrate: '2000k', audio_bitrate: '128k', resolution: '1280:720', maxrate: '3000k' },
  high_quality: { name: 'high_quality', description: 'Fibra - 1080p', preset: 'slow', video_bitrate: '4000k', audio_bitrate: '192k', resolution: '1920:1080', maxrate: '6000k' },
  master: { name: 'master', description: '4K - Calidad original', preset: 'slow', video_bitrate: '8000k', audio_bitrate: '256k', resolution: 'Original', maxrate: '12000k' },
}

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <OptimizePage />
    </QueryClientProvider>,
  )
}

describe('Admin /optimize (legacy optimizer replica)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGet.mockImplementation((url: string) => {
      if (String(url).includes('/optimizer/profiles')) {
        return Promise.resolve(PROFILES)
      }
      return Promise.resolve([])
    })
  })

  it('renderiza las 5 tarjetas de perfil de optimización', async () => {
    renderPage()

    await screen.findByText('Ultra Rápido')
    await screen.findByText('Rápido')
    await screen.findByText('Balanceado')
    await screen.findByText('Alta Calidad')
    await screen.findByText('Master')
  })

  it('la tarjeta de perfil activa tiene borde dorado (--a-accent)', async () => {
    renderPage()

    await screen.findByText('Balanceado')
    const active = screen.getByText('Balanceado').closest('[data-profile="balanced"]')
    expect(active).toBeInTheDocument()
    expect(active).toHaveClass(styles.selected)
  })

  it('renderiza el formulario de subida: "Elegir archivo" e "Subir"', async () => {
    renderPage()

    await screen.findByText('Elegir archivo')
    expect(screen.getByRole('button', { name: /^Subir$/ })).toBeInTheDocument()
    expect(screen.queryByLabelText(/video/i)).toBeInTheDocument()
  })

  it('renderiza la tabla de estado de procesamiento (Frames, FPS, Duración, Bitrate, Velocidad)', async () => {
    renderPage()

    await screen.findByText('Estado de procesamiento')
    expect(screen.getByText('Frames')).toBeInTheDocument()
    expect(screen.getByText('FPS')).toBeInTheDocument()
    expect(screen.getAllByText('Duración').length).toBeGreaterThanOrEqual(2)
    expect(screen.getByText('Bitrate')).toBeInTheDocument()
    expect(screen.getByText('Velocidad')).toBeInTheDocument()
  })

  it('renderiza la tabla de información del vídeo original (Nombre, Duración, Resolución, Formato, Códec vídeo, Códec audio, Tamaño)', async () => {
    renderPage()

    await screen.findByText('Información del vídeo original')
    expect(screen.getByText('Nombre')).toBeInTheDocument()
    expect(screen.getAllByText('Duración').length).toBeGreaterThanOrEqual(2)
    expect(screen.getByText('Resolución')).toBeInTheDocument()
    expect(screen.getByText('Formato')).toBeInTheDocument()
    expect(screen.getByText('Códec vídeo')).toBeInTheDocument()
    expect(screen.getByText('Códec audio')).toBeInTheDocument()
    expect(screen.getByText('Tamaño')).toBeInTheDocument()
  })

  it('consume el endpoint real de perfiles /optimizer/profiles', async () => {
    renderPage()

    await screen.findByText('Balanceado')
    expect(mockGet).toHaveBeenCalledWith('/optimizer/profiles')
  })

  it('no simula una subida ni un progreso falsos', async () => {
    renderPage()

    await screen.findByText('Balanceado')
    expect(screen.queryByText(/subiendo/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/procesando/i)).not.toBeInTheDocument()
  })
})
