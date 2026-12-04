import { RefObject, useCallback, useEffect, useState } from 'react'
import { flushSync } from 'react-dom'

type IosVideo = HTMLVideoElement & { webkitEnterFullscreen?: () => void }

/** `lock` no está en los tipos del DOM ni en todos los navegadores. */
type Orientation = { lock?: (to: string) => Promise<void>; unlock?: () => void }

const orientation = () => window.screen.orientation as unknown as Orientation | undefined

/** Solo funciona en pantalla completa; en escritorio el navegador lo rechaza. */
const lockLandscape = () => orientation()?.lock?.('landscape').catch(() => {})

/**
 * Capa de reproducción a pantalla completa. Abrirla añade una entrada al
 * historial para que «atrás» vuelva a la ficha.
 */
export function useCinemaMode(
  layerRef: RefObject<HTMLDivElement>,
  videoRef: RefObject<HTMLVideoElement>,
  onClose: () => void
) {
  const [isOpen, setIsOpen] = useState(false)

  const open = () => {
    // La capa debe estar visible dentro del mismo gesto que pide pantalla completa.
    flushSync(() => setIsOpen(true))
    // Se conserva el estado que ya hubiera: el router de Next lo necesita.
    window.history.pushState({ ...window.history.state, cinema: true }, '')
    const layer = layerRef.current
    if (layer?.requestFullscreen) {
      layer.requestFullscreen().then(lockLandscape).catch(() => {})
    } else {
      ;(videoRef.current as IosVideo | null)?.webkitEnterFullscreen?.()
    }
  }

  /** Todas las salidas pasan por el historial. */
  const close = useCallback(() => window.history.back(), [])

  useEffect(() => {
    if (!isOpen) return
    const video = videoRef.current
    const leave = () => {
      setIsOpen(false)
      onClose()
      orientation()?.unlock?.()
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {})
    }
    const leftFullscreen = () => {
      if (!document.fullscreenElement) close()
    }
    window.addEventListener('popstate', leave)
    document.addEventListener('fullscreenchange', leftFullscreen)
    video?.addEventListener('webkitendfullscreen', close)
    return () => {
      window.removeEventListener('popstate', leave)
      document.removeEventListener('fullscreenchange', leftFullscreen)
      video?.removeEventListener('webkitendfullscreen', close)
    }
  }, [isOpen, close, onClose, videoRef])

  return { isOpen, open, close }
}
