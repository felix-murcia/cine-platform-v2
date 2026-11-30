import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { CastModal } from './CastModal'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({ apiClient: { get: vi.fn(), post: vi.fn() } }))

const STREAM = 'http://localhost/api/v1/stream/abc'

describe('CastModal (hallazgo 103)', () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => ({
      devices: url.includes('chromecast')
        ? [{ name: 'Salón', host: 'cc.local', port: 8009 }]
        : [{ name: 'Tele', av_control_url: 'http://tele/av' }],
    }))
    vi.mocked(apiClient.post).mockReset().mockResolvedValue({})
  })

  it.each([
    ['Chromecast', 'Salón', '/cast/chromecast/play'],
    ['Smart TV (DLNA)', 'Tele', '/cast/play'],
  ])('envía la reproducción desde la pestaña %s', async (tab, device, endpoint) => {
    render(<CastModal isOpen onClose={() => {}} streamUrl={STREAM} />)
    fireEvent.click(screen.getByText(tab))
    await screen.findByText(device)

    expect(screen.getByRole('button', { name: new RegExp(`${device}.*Enviar`) })).toBeTruthy()
    // Hallazgo 105: toda la fila envía, no solo la etiqueta.
    fireEvent.click(screen.getByText(device))

    await waitFor(() =>
      expect(apiClient.post).toHaveBeenCalledWith(
        endpoint,
        expect.objectContaining({ stream_url: STREAM }),
      ),
    )
    expect(await screen.findByText(new RegExp(`Enviado a ${device}`))).toBeTruthy()
  })
})
