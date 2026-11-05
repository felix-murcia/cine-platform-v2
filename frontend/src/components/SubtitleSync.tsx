"use client"

import { useState } from 'react'

interface SubtitleSyncProps {
  videoRef: React.RefObject<HTMLVideoElement>
}

/**
 * Sincronización de subtítulos (patrón legacy: ±0.5s).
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
    <div className="subtitle-sync">
      <button onClick={() => shift(-0.5)}>-0.5s</button>
      <span className="subtitle-sync-labels">
        <span>Atrasar subtítulos</span>
        <span>{delay}s</span>
      </span>
      <button onClick={() => shift(0.5)}>+0.5s</button>
    </div>
  )
}