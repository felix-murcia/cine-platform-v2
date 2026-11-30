import { describe, it, expect } from 'vitest'
import { statusTone } from './statusTone'

describe('statusTone (hallazgo 133)', () => {
  it.each([
    ['toneOk', ['completed', 'seeding']],
    ['toneInfo', ['downloading', 'checking', 'started', 'running']],
    ['toneWarn', ['stopped', 'queued', 'download_wait', 'check_wait', 'seed_wait', 'pending']],
    ['toneError', ['error', 'failed']],
    ['toneMuted', ['cancelled']],
  ])('%s: %j', (tono, estados) => {
    for (const estado of estados) expect(statusTone(estado)).toContain(tono)
  })

  it('un estado desconocido o ausente queda en espera', () => {
    expect(statusTone('otro')).toContain('toneWarn')
    expect(statusTone(null)).toContain('toneWarn')
  })
})
