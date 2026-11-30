import styles from './statusTone.module.css'

// Una sola regla de color para el estado, sea cual sea la pantalla.
const TONES: Record<string, string> = {
  completed: styles.toneOk,
  seeding: styles.toneOk,
  downloading: styles.toneInfo,
  checking: styles.toneInfo,
  started: styles.toneInfo,
  running: styles.toneInfo,
  error: styles.toneError,
  failed: styles.toneError,
  cancelled: styles.toneMuted,
}

/** Todo lo que no está aquí (detenido, en cola, pendiente…) está parado o esperando. */
export function statusTone(status?: string | null): string {
  return TONES[status ?? ''] ?? styles.toneWarn
}
