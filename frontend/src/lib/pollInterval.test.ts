import { describe, it, expect } from 'vitest'

import { jobsPollInterval, torrentsPollInterval, FAST_POLL_MS, IDLE_POLL_MS } from './pollInterval'

const list = (...statuses: string[]) => statuses.map((status) => ({ status }))

describe('frecuencia de consulta', () => {
  it.each(['downloading', 'checking', 'check_wait', 'download_wait'])(
    'es rápida con una descarga en %s',
    (status) => {
      expect(torrentsPollInterval(list('stopped', status))).toBe(FAST_POLL_MS)
    },
  )

  it('es lenta con las descargas paradas, sembrando o sin descargas', () => {
    expect(torrentsPollInterval(list('stopped', 'seeding', 'seed_wait'))).toBe(IDLE_POLL_MS)
    expect(torrentsPollInterval([])).toBe(IDLE_POLL_MS)
    expect(torrentsPollInterval(undefined)).toBe(IDLE_POLL_MS)
  })

  it.each(['queued', 'started', 'running'])('es rápida con un trabajo en %s', (status) => {
    expect(jobsPollInterval(list('completed', status))).toBe(FAST_POLL_MS)
  })

  it('es lenta cuando todos los trabajos han terminado', () => {
    expect(jobsPollInterval(list('completed', 'failed', 'cancelled'))).toBe(IDLE_POLL_MS)
  })
})
