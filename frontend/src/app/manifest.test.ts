import { existsSync } from 'fs'
import { join } from 'path'
import { NextRequest } from 'next/server'
import { describe, expect, it } from 'vitest'
import { config, middleware } from '@/middleware'
import manifest from './manifest'

describe('aplicación instalable', () => {
  it('se abre sin barra del navegador y siempre en vertical', () => {
    expect(manifest()).toMatchObject({
      display: 'standalone',
      orientation: 'portrait',
      start_url: '/',
    })
  })

  it('los iconos declarados existen', () => {
    const icons = manifest().icons ?? []
    expect(icons.map((icon) => icon.sizes)).toEqual(['192x192', '512x512', '512x512'])
    icons.forEach((icon) => expect(existsSync(join('public', icon.src))).toBe(true))
  })

  it('manifest e iconos se sirven sin sesión', async () => {
    const paths = ['/manifest.webmanifest', ...(manifest().icons ?? []).map((icon) => icon.src)]
    for (const path of paths) {
      const response = await middleware(new NextRequest(`http://app.test${path}`))
      expect(response.headers.get('location')).toBeNull()
    }
    expect(config.matcher).toHaveLength(1)
  })
})
