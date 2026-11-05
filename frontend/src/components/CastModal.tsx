"use client"

import { useState } from 'react'
import { FilmIcon, PhoneIcon } from '@/lib/icons'

interface CastModalProps {
  isOpen: boolean
  onClose: () => void
  movieTitle?: string
  posterUrl?: string | null
}

interface CastTab {
  id: 'dlna' | 'qr' | 'chromecast'
  label: string
}

/**
 * Modal para "Enviar a TV" con tabs DLNA / QR / Chromecast.
 * MVP: muestra lista de dispositivos sugeridos (DLNA) y preview de enlace (QR).
 * Chromecast: placeholder para futura integración.
 */
export function CastModal({
  isOpen,
  onClose,
  movieTitle,
  posterUrl,
}: CastModalProps) {
  const [activeTab, setActiveTab] = useState<CastTab>({
    id: 'dlna',
    label: 'Smart TV (DLNA)',
  })

  const tabs: CastTab[] = [
    { id: 'dlna', label: 'Smart TV (DLNA)' },
    { id: 'qr', label: 'QR / Enlace' },
    { id: 'chromecast', label: 'Chromecast' },
  ]

  const dlnaSuggests = [
    { name: 'Televisor LG OLED 55"', icon: '📺' },
    { name: 'TV Samsung QLED 4K', icon: '📺' },
    { name: 'Proyector Xiaomi', icon: '🔆' },
    { name: 'Fire TV Cube', icon: '▦' },
  ]

  if (!isOpen) return null

  return (
    <div className="cast-modal">
      <div className="cast-modal-content">
        {/* Header */}
        <div className="cast-modal-header">
          <h3>Enviar a TV — {movieTitle}</h3>
          <button className="cast-modal-close" onClick={onClose} aria-label="Cerrar">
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
              className={`cast-tab${activeTab.id === tab.id ? ' cast-tab-active' : ''}`}
              onClick={() => setActiveTab(tab)}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Tab content */}
        <div style={{ width: '100%' }}>
          {activeTab.id === 'dlna' && (
            <>
              <p className="dlna-note">
                Encuentra dispositivos Smart TV en la misma red.
              </p>
              <div className="cast-device-list">
                {dlnaSuggests.map((device, i) => (
                  <div key={i} className="cast-device-item">
                    <span style={{ marginRight: '8px' }}>{device.icon}</span>
                    <span>{device.name}</span>
                  </div>
                ))}
              </div>
            </>
          )}

          {activeTab.id === 'qr' && (
            <>
              <p className="qr-note">Enlace para compartir esta película:</p>
              <div className="cast-qr-code">
                <div className="qr-text">{window.location.href.split('?')[0]}</div>
              </div>
            </>
          )}

          {activeTab.id === 'chromecast' && (
            <p className="chromecast-note">
              Función disponible en la próxima ventana de mantenimiento.
            </p>
          )}
        </div>

        {/* Poster preview */}
        {posterUrl && (
          <img
            src={posterUrl}
            alt={movieTitle || 'Poster'}
            className="cast-poster-preview"
            style={{ maxWidth: '70px', maxHeight: 'auto' }}
          />
        )}
      </div>
    </div>
  )
}

// Re-export icons used inside the component to keep import together
export { FilmIcon, PhoneIcon }
