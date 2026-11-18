"use client"

import { useEffect, useState, useCallback } from "react"

/**
 * Sincronización de subtítulos (patrón legacy: ±0.5s).
 * Llama a onShift para desplazar los VTTCue del track activo del <video>.
 * El control se habilita reactivamente cuando el video tiene un track de subtítulos.
 */
export function SubtitleSync({
  videoRef,
  onShift,
}: {
  videoRef: React.RefObject<HTMLVideoElement>
  onShift: (step: number) => void
}) {
  const [hasTrack, setHasTrack] = useState(false)
  const [delay, setDelay] = useState("0.0")

  const checkTracks = useCallback(() => {
    const video = videoRef.current
    if (!video) {
      setHasTrack(false)
      return
    }
    const tracks = Array.from(video.textTracks || [])
    const hasSubtitles = tracks.some((t) => t.kind === "subtitles")
    setHasTrack(hasSubtitles)
    setDelay(video.dataset.subtitleDelay || "0.0")
  }, [videoRef])

  // Vigilar cambios en los tracks del video (carga asíncrona del <track>)
  useEffect(() => {
    const video = videoRef.current
    if (!video) return

    checkTracks()

    // Los textTracks se cargan de forma asíncrona; vigilar eventos del video
    const handleLoad = () => checkTracks()
    const handleAddTrack = () => checkTracks()

    video.addEventListener("load", handleLoad)
    const tt = video.textTracks
    if (tt && typeof tt.addEventListener === "function") {
      tt.addEventListener("addtrack", handleAddTrack)
    }

    return () => {
      video.removeEventListener("load", handleLoad)
      const tt2 = video.textTracks
      if (tt2 && typeof tt2.removeEventListener === "function") {
        tt2.removeEventListener("addtrack", handleAddTrack)
      }
    }
  }, [videoRef, checkTracks])

  // Refrescar el delay mostrado periódicamente mientras hay track
  useEffect(() => {
    if (!hasTrack) return
    const id = setInterval(() => {
      const video = videoRef.current
      if (video?.dataset.subtitleDelay) {
        setDelay(video.dataset.subtitleDelay)
      }
    }, 500)
    return () => clearInterval(id)
  }, [hasTrack, videoRef])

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
        {delay}s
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
