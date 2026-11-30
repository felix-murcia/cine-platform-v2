import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { CastModal } from './CastModal'
import { apiClient } from '@/lib/api'
import { useCastStore } from '@/stores/castStore'

vi.mock('@/lib/api', () => ({ apiClient: { get: vi.fn(), post: vi.fn() } }))

const STREAM = 'http://localhost/api/v1/stream/abc'

const CASOS = [
  {
    tab: 'Chromecast',
    device: 'Salón',
    play: '/cast/chromecast/play',
    stop: '/cast/chromecast/stop',
    target: { host: 'cc.local', port: 8009 },
  },
  {
    tab: 'Smart TV (DLNA)',
    device: 'Tele',
    play: '/cast/play',
    stop: '/cast/stop',
    target: { av_control_url: 'http://tele/av' },
  },
]

async function abrir(tab: string, device: string) {
  const view = render(<CastModal isOpen onClose={() => {}} streamUrl={STREAM} />)
  fireEvent.click(screen.getByText(tab))
  await screen.findByText(device)
  return view
}

const boton = (device: string, accion: string) =>
  screen.queryByRole('button', { name: new RegExp(`${device}.*${accion}`) })

describe('CastModal (hallazgos 103, 105 y 106)', () => {
  beforeEach(() => {
    useCastStore.setState({ casting: {} })
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => ({
      devices: url.includes('chromecast')
        ? [{ name: 'Salón', host: 'cc.local', port: 8009 }]
        : [{ name: 'Tele', av_control_url: 'http://tele/av' }],
    }))
    vi.mocked(apiClient.post).mockReset().mockResolvedValue({})
  })

  it.each(CASOS)('alterna Enviar y Detener en $tab', async ({ tab, device, play, stop, target }) => {
    await abrir(tab, device)
    expect(boton(device, 'Detener')).toBeNull()

    fireEvent.click(screen.getByText(device))
    await waitFor(() => expect(boton(device, 'Detener')).toBeTruthy())
    expect(boton(device, 'Enviar')).toBeNull()
    expect(apiClient.post).toHaveBeenCalledWith(
      play,
      expect.objectContaining({ stream_url: STREAM }),
    )

    fireEvent.click(screen.getByText(device))
    await waitFor(() => expect(boton(device, 'Enviar')).toBeTruthy())
    expect(boton(device, 'Detener')).toBeNull()
    expect(apiClient.post).toHaveBeenLastCalledWith(stop, target)
  })

  it('sigue ofreciendo Detener al cerrar y reabrir la ventana', async () => {
    const view = await abrir('Chromecast', 'Salón')
    fireEvent.click(screen.getByText('Salón'))
    await waitFor(() => expect(boton('Salón', 'Detener')).toBeTruthy())
    view.unmount()

    await abrir('Chromecast', 'Salón')

    expect(boton('Salón', 'Detener')).toBeTruthy()
  })

  it('un fallo al detener conserva Detener y avisa', async () => {
    useCastStore.setState({ casting: { 'cc.local:8009': true } })
    vi.mocked(apiClient.post).mockRejectedValue(new Error('red'))
    await abrir('Chromecast', 'Salón')

    fireEvent.click(screen.getByText('Salón'))

    expect(await screen.findByText(/No se pudo detener Salón/)).toBeTruthy()
    expect(boton('Salón', 'Detener')).toBeTruthy()
  })
})

describe('CastModal: encabezado', () => {
  it('muestra el título encima del aviso de envío', async () => {
    useCastStore.setState({ casting: {} })
    vi.mocked(apiClient.get).mockResolvedValue({
      devices: [{ name: 'Salón', host: 'cc.local', port: 8009 }],
    })
    vi.mocked(apiClient.post).mockReset().mockResolvedValue({})
    render(<CastModal isOpen onClose={() => {}} streamUrl={STREAM} movieTitle="Alien" />)
    fireEvent.click(screen.getByText('Chromecast'))
    fireEvent.click(await screen.findByText('Salón'))

    const aviso = await screen.findByRole('status')
    const titulo = screen.getByRole('heading', { name: 'Enviar a TV — Alien' })

    expect(aviso.textContent).toContain('Enviado a Salón')
    expect(titulo.nextElementSibling).toBe(aviso)
    expect(titulo.parentElement?.className).toBe('cast-modal-title')
  })
})

describe('CastModal: diseño y accesibilidad', () => {
  beforeEach(() => {
    useCastStore.setState({ casting: {} })
    vi.mocked(apiClient.get).mockResolvedValue({ devices: [] })
  })

  it('es un diálogo con nombre que se cierra con Escape', async () => {
    const onClose = vi.fn()
    render(<CastModal isOpen onClose={onClose} streamUrl={STREAM} movieTitle="Alien" />)
    expect(screen.getByRole('dialog', { name: 'Enviar a TV — Alien' })).toBeTruthy()

    fireEvent.keyDown(document, { key: 'Escape' })

    expect(onClose).toHaveBeenCalled()
    await screen.findByText(/No se encontraron/)
  })

  it.each(['Smart TV (DLNA)', 'Chromecast'])(
    'sin dispositivos en %s muestra un único estado vacío con su botón',
    async (tab) => {
      render(<CastModal isOpen onClose={() => {}} streamUrl={STREAM} />)
      fireEvent.click(screen.getByRole('button', { name: tab }))

      const boton = await screen.findByRole('button', { name: 'Refrescar búsqueda' })

      expect(boton.className).toContain('cast-btn-secondary')
      expect(screen.getByRole('button', { name: tab }).getAttribute('aria-pressed')).toBe('true')
      expect(screen.queryByText(/encontrados:/)).toBeNull()
    },
  )
})

describe('CastModal: motivo del error (hallazgo 104)', () => {
  const fallo = new Error('API error 502: {"detail":"El receptor no responde","type":"CastFailedError"}')

  beforeEach(() => {
    vi.mocked(apiClient.get).mockResolvedValue({
      devices: [{ name: 'Salón', host: 'cc.local', port: 8009 }],
    })
    vi.mocked(apiClient.post).mockReset().mockRejectedValue(fallo)
  })

  it.each([
    ['enviar', {} as Record<string, boolean>],
    ['detener', { 'cc.local:8009': true }],
  ])('muestra el motivo del servidor al fallar al %s', async (_, casting) => {
    useCastStore.setState({ casting })
    await abrir('Chromecast', 'Salón')

    fireEvent.click(screen.getByText('Salón'))

    expect((await screen.findByRole('status')).textContent).toContain('El receptor no responde')
  })
})
