"use client"

import { useState } from 'react'

interface SubtitleSyncProps {
  videoRef: React.RefObject<HTMLVideoElement>
}

/**
 * Sincronización de subtítulos (patrón legacy: ±0.5s).
 * Se renderiza como control compacto dentro de la barra del reproductor.
 * Guarda el delay acumulado en data-subtitle-delay del <video>.
 */
export function SubtitleSync({ videoRef }: SubtitleSyncProps) {
  const [delay, setDelay] = useState('0.0')

  const shift = (step: number) => {
    const newValue = parseFloat(delay) + step
    setDelay(newValue.toFixed(1))
    const video = videoRef.current
    if (video) {
      const currentDelay = parseFloat(video.dataset.subtitleDelay || '0')
      video.dataset.subtitleDelay = String(currentDelay + step)
    }
  }

  return (
    <div className="subtitle-sync-control">
      <span className="subtitle-sync-label">Sincronizar subtítulos</span>
      <button className="subtitle-sync-btn" onClick={() => shift(-0.5)} title="Atrasar subtítulos (-0.5s)">
        -0.5s
      </button>
      <span className="subtitle-sync-value" title="Ajuste actual">{delay}s</span>
      <button className="subtitle-sync-btn" onClick={() => shift(0.5)} title="Adelantar subtítulos (+0.5s)">
        +0.5s
      </button>
    </div>
  )
}
