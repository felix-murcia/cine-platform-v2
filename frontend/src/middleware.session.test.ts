// @vitest-environment node
import { NextRequest } from 'next/server'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { middleware } from './middleware'

const conCookie = (ruta: string) =>
  new NextRequest(`http://app${ruta}`, { headers: { cookie: 'cine_access_token=t' } })

const backendResponde = (status: number) =>
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('', { status })))

describe('login con cookie de sesion (hallazgo 123)', () => {
  vi.stubEnv('BACKEND_URL', 'http://backend')

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('con la cookie caducada muestra el login y la borra', async () => {
    backendResponde(401)

    const response = await middleware(conCookie('/login'))

    expect(response.headers.get('location')).toBeNull()
    expect(response.headers.get('set-cookie')).toMatch(/cine_access_token=;.*Expires=Thu, 01 Jan 1970/)
  })

  it('con la sesion valida redirige al inicio', async () => {
    backendResponde(200)

    const response = await middleware(conCookie('/login'))

    expect(response.headers.get('location')).toBe('http://app/')
  })

  it('si el backend no responde muestra el login sin borrar la cookie', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('sin red')))

    const response = await middleware(conCookie('/login'))

    expect(response.headers.get('location')).toBeNull()
    expect(response.headers.get('set-cookie')).toBeNull()
  })
})
