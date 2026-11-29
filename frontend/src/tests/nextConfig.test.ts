// @vitest-environment node
import { afterEach, describe, expect, it, vi } from 'vitest'

const VARIABLES = {
  BACKEND_URL: 'http://localhost:5000',
  IMAGE_REMOTE_HOSTS: 'uno.test,dos.test',
  NEXT_PUBLIC_QR_API_URL: 'http://localhost:1/qr',
  NEXT_PUBLIC_VIDEO_EMBED_URL: 'http://localhost:1/embed',
  FONTS_STYLESHEET_URL: 'http://localhost:1/css',
  FONTS_FILES_ORIGIN: 'http://localhost:1',
}

async function loadConfig(env: Record<string, string>) {
  vi.resetModules()
  for (const [name, value] of Object.entries(env)) vi.stubEnv(name, value)
  return (await import('../../next.config.mjs')).default
}

describe('next.config (ADR-032)', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  it('toma los hosts de imagen del entorno', async () => {
    const config = await loadConfig(VARIABLES)
    expect(config.images?.domains).toEqual(['uno.test', 'dos.test'])
  })

  it('no arranca si falta una dirección', async () => {
    await expect(loadConfig({ ...VARIABLES, BACKEND_URL: '' })).rejects.toThrow(
      'BACKEND_URL',
    )
  })
})
