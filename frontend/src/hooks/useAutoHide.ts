import { useCallback, useEffect, useState } from 'react'

const HIDE_AFTER_MS = 3000

/** Visible al llamar a `reveal`; se oculta sola salvo que `pinned` lo impida. */
export function useAutoHide(pinned: boolean) {
  const [visible, setVisible] = useState(true)
  const [touches, setTouches] = useState(0)

  const reveal = useCallback(() => {
    setVisible(true)
    setTouches((count) => count + 1)
  }, [])

  useEffect(() => {
    if (pinned) {
      setVisible(true)
      return
    }
    const timer = setTimeout(() => setVisible(false), HIDE_AFTER_MS)
    return () => clearTimeout(timer)
  }, [pinned, touches])

  return { visible, reveal }
}
