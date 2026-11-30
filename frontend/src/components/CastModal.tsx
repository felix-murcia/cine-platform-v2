"use client"

import { useState, useEffect, useCallback } from 'react'
import { FilmIcon, PhoneIcon } from '@/lib/icons'
import { apiClient } from '@/lib/api'
import { apiErrorDetail } from '@/lib/apiErrorDetail'
import { useCastStore } from '@/stores/castStore'

interface CastModalProps {
  isOpen: boolean
  onClose: () => void
  movieTitle?: string
  posterUrl?: string | null
  streamUrl?: string | null
}

interface CastTab {
  id: 'dlna' | 'qr' | 'chromecast'
  label: string
}

interface CastDevice {
  name: string
  host?: string
  port?: number
  av_control_url?: string
  location?: string
  uuid?: string
  type: 'dlna' | 'chromecast'
}

interface DeviceRowProps {
  name: string
  label: string
  disabled: boolean
  onClick: () => void
}

function TvIcon() {
  return (
    <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
      <rect x="2" y="5" width="20" height="13" rx="2" />
      <path d="M8 22h8" />
    </svg>
  )
}

/** Toda la tarjeta es el botón: envía o, si ya está emitiendo, detiene. */
function DeviceRow({ name, label, disabled, onClick }: DeviceRowProps) {
  return (
    <button type="button" className="cast-device-item" onClick={onClick} disabled={disabled}>
      <span className="cast-device-name">
        <TvIcon />
        <span>{name}</span>
      </span>
      <span className="cast-send-btn">{label}</span>
    </button>
  )
}

interface DevicePanelProps {
  note: string
  emptyText: string
  loading: boolean
  devices: CastDevice[]
  onRefresh: () => void
  renderDevice: (device: CastDevice) => React.ReactNode
}

/** Un solo estado a la vez: buscando, vacío o lista. */
function DevicePanel({ note, emptyText, loading, devices, onRefresh, renderDevice }: DevicePanelProps) {
  if (devices.length > 0) {
    return (
      <>
        <p className="cast-note">{note}</p>
        <div className="cast-device-list">{devices.map(renderDevice)}</div>
      </>
    )
  }
  if (loading) return <p className="cast-empty">Buscando dispositivos…</p>
  return (
    <div className="cast-empty">
      <p>{emptyText}</p>
      <button type="button" className="cast-btn-secondary" onClick={onRefresh}>
        Refrescar búsqueda
      </button>
    </div>
  )
}

const deviceKey = (device: CastDevice) => device.av_control_url ?? `${device.host}:${device.port}`

/**
 * Modal para "Enviar a TV" con tabs DLNA / QR / Chromecast.
 *
 * DLNA: descubre dispositivos MediaRenderer en la red local (GET /cast/devices)
 * y les envía la reproducción (POST /cast/play).
 * Chromecast: descubre Chromecasts vía mDNS (GET /cast/chromecast/devices)
 * y les envía la reproducción (POST /cast/chromecast/play).
 * QR: muestra el enlace directo para compartir.
 */
export function CastModal({
  isOpen,
  onClose,
  movieTitle,
  posterUrl,
  streamUrl,
}: CastModalProps) {
  const { casting, setCasting } = useCastStore()
  const [activeTab, setActiveTab] = useState<CastTab>({
    id: 'dlna',
    label: 'Smart TV (DLNA)',
  })

  const [dlnaDevices, setDlnaDevices] = useState<CastDevice[]>([])
  const [ccDevices, setCcDevices] = useState<CastDevice[]>([])
  const [dlnaLoading, setDlnaLoading] = useState(false)
  const [ccLoading, setCcLoading] = useState(false)
  const [sending, setSending] = useState<{ device: string; type: string } | null>(null)
  const [result, setResult] = useState<{ ok: boolean; message: string } | null>(null)

  const tabs: CastTab[] = [
    { id: 'dlna', label: 'Smart TV (DLNA)' },
    { id: 'qr', label: 'QR / Enlace' },
    { id: 'chromecast', label: 'Chromecast' },
  ]

  const baseUrl = (streamUrl || window.location.origin).replace(
    /\/api\/v1\/stream\/.*$/,
    '',
  )

  const shareUrl =
    typeof window !== 'undefined' ? window.location.href : baseUrl

  const discoverDlna = useCallback(async () => {
    setDlnaLoading(true)
    try {
      const data = await apiClient.get<{ devices: CastDevice[] }>(
        '/cast/devices?refresh=1',
      )
      setDlnaDevices((data.devices || []).map((d) => ({ ...d, type: 'dlna' })))
    } catch {
      setDlnaDevices([])
    } finally {
      setDlnaLoading(false)
    }
  }, [])

  const discoverCc = useCallback(async () => {
    setCcLoading(true)
    try {
      const data = await apiClient.get<{ devices: CastDevice[] }>(
        '/cast/chromecast/devices?refresh=1',
      )
      setCcDevices((data.devices || []).map((d) => ({ ...d, type: 'chromecast' })))
    } catch {
      setCcDevices([])
    } finally {
      setCcLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!isOpen) {
      setResult(null)
      return
    }
    // Descubrir dispositivos DLNA al abrir el modal
    discoverDlna()
  }, [isOpen, discoverDlna])

  useEffect(() => {
    if (activeTab.id === 'chromecast') {
      discoverCc()
    }
  }, [activeTab.id, discoverCc])

  useEffect(() => {
    if (!isOpen) return
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', closeOnEscape)
    return () => document.removeEventListener('keydown', closeOnEscape)
  }, [isOpen, onClose])

  const sendToDevice = async (device: CastDevice) => {
    if (!streamUrl) {
      setResult({ ok: false, message: 'No hay URL de stream disponible' })
      return
    }
    setSending({ device: device.name, type: device.type })
    setResult(null)
    try {
      if (device.type === 'dlna') {
        await apiClient.post('/cast/play', {
          av_control_url: device.av_control_url,
          stream_url: streamUrl,
          title: movieTitle || 'Película',
        })
      } else {
        await apiClient.post('/cast/chromecast/play', {
          host: device.host,
          port: device.port,
          stream_url: streamUrl,
          title: movieTitle || 'Película',
        })
      }
      setCasting(deviceKey(device), true)
      setResult({ ok: true, message: `Enviado a ${device.name}` })
    } catch (error) {
      setResult({
        ok: false,
        message: apiErrorDetail(error) ?? `No se pudo enviar a ${device.name}`,
      })
    } finally {
      setSending(null)
    }
  }

  const stopDevice = async (device: CastDevice) => {
    setResult(null)
    try {
      if (device.type === 'dlna') {
        await apiClient.post('/cast/stop', { av_control_url: device.av_control_url })
      } else {
        await apiClient.post('/cast/chromecast/stop', { host: device.host, port: device.port })
      }
      setCasting(deviceKey(device), false)
      setResult({ ok: true, message: `Detenido en ${device.name}` })
    } catch (error) {
      setResult({
        ok: false,
        message: apiErrorDetail(error) ?? `No se pudo detener ${device.name}`,
      })
    }
  }

  const toggleDevice = (device: CastDevice) =>
    casting[deviceKey(device)] ? stopDevice(device) : sendToDevice(device)

  const actionLabel = (device: CastDevice) => {
    if (sending?.device === device.name) return 'Enviando…'
    return casting[deviceKey(device)] ? 'Detener' : 'Enviar'
  }

  if (!isOpen) return null

  const renderDevice = (device: CastDevice) => (
    <DeviceRow
      key={device.location || device.uuid || device.host || device.name}
      name={device.name}
      label={actionLabel(device)}
      disabled={sending !== null}
      onClick={() => toggleDevice(device)}
    />
  )

  return (
    <div className="cast-modal">
      <div
        className="cast-modal-content"
        role="dialog"
        aria-modal="true"
        aria-labelledby="cast-modal-heading"
      >
        {/* Header */}
        <div className="cast-modal-header">
          <div className="cast-modal-title">
            <h3 id="cast-modal-heading">Enviar a TV — {movieTitle}</h3>
            {result && (
              <p
                role="status"
                className={`cast-result ${result.ok ? 'cast-result-ok' : 'cast-result-error'}`}
              >
                {result.ok ? '✓' : '✗'} {result.message}
              </p>
            )}
          </div>
          <button type="button" className="cast-modal-close" onClick={onClose} aria-label="Cerrar" autoFocus>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
              <path d="M18 6L6 18M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Tabs */}
        <div className="cast-tabs">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              aria-pressed={activeTab.id === tab.id}
              className={`cast-tab${activeTab.id === tab.id ? ' cast-tab-active' : ''}`}
              onClick={() => setActiveTab(tab)}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Tab content */}
        <div className="cast-panel">
          {activeTab.id === 'dlna' && (
            <DevicePanel
              note="Smart TV encontrados en tu red:"
              emptyText="No se encontraron dispositivos Smart TV en la red."
              loading={dlnaLoading}
              devices={dlnaDevices}
              onRefresh={discoverDlna}
              renderDevice={renderDevice}
            />
          )}

          {activeTab.id === 'qr' && (
            <>
              <p className="cast-note">Enlace para compartir esta película:</p>
              <div className="cast-qr-code">
                <img
                  src={`${process.env.NEXT_PUBLIC_QR_API_URL}?size=200x200&data=${encodeURIComponent(shareUrl)}`}
                  alt="Código QR"
                  onError={(e) => {
                    e.currentTarget.style.display = 'none'
                  }}
                />
              </div>
              <p className="cast-note">Escanea con tu Smart TV o abre el enlace en su navegador.</p>
            </>
          )}

          {activeTab.id === 'chromecast' && (
            <DevicePanel
              note="Dispositivos Chromecast encontrados:"
              emptyText="No se encontraron Chromecasts en la red."
              loading={ccLoading}
              devices={ccDevices}
              onRefresh={discoverCc}
              renderDevice={renderDevice}
            />
          )}
        </div>

        {/* Poster preview */}
        {posterUrl && (
          <img
            src={posterUrl}
            alt={movieTitle || 'Poster'}
            className="cast-poster-preview"
          />
        )}
      </div>
    </div>
  )
}

// Re-export icons used inside the component to keep import together
export { FilmIcon, PhoneIcon }
