"use client"

interface SubtitleSyncProps {
  videoRef: React.RefObject<HTMLVideoElement>
  onShift: (step: number) => void
}

/**
 * Sincronización de subtítulos (patrón legacy: ±0.5s).
 * Llama a onShift para desplazar los VTTCue del track activo del <video>.
 * El control se muestra siempre; si no hay track de subtítulos, no hace efecto.
 */
export function SubtitleSync({ videoRef, onShift }: SubtitleSyncProps) {
  const hasTrack = Boolean(
    videoRef.current &&
      Array.from(videoRef.current.textTracks || []).some(
        (t) => t.kind === 'subtitles'
      )
  )

  return (
    <div className="subtitle-sync-control">
      <span className="subtitle-sync-label">Sincronizar subtítulos</span>
      <button
        className="subtitle-sync-btn"
        onClick={() => onShift(-0.5)}
        title="Atrasar subtítulos (-0.5s)"
        disabled={!hasTrack}
      >
        -0.5s
      </button>
      <span className="subtitle-sync-value" title="Ajuste actual">
        {videoRef.current?.dataset.subtitleDelay || '0.0'}s
      </span>
      <button
        className="subtitle-sync-btn"
        onClick={() => onShift(0.5)}
        title="Adelantar subtítulos (+0.5s)"
        disabled={!hasTrack}
      >
        +0.5s
      </button>
    </div>
  )
}
