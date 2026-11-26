// @vitest-environment node
import { NextRequest } from 'next/server'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { middleware } from './middleware'

describe('proxy del callback OAuth', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('entrega la redireccion al navegador sin seguirla', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(null, { status: 303, headers: { location: 'http://app/login?error=x' } })
    )
    vi.stubGlobal('fetch', fetchMock)

    const response = await middleware(
      new NextRequest('http://app/api/v1/users/auth/callback?state=s&error=x')
    )

    expect(fetchMock.mock.calls[0][1].redirect).toBe('manual')
    expect(response.status).toBe(303)
    expect(response.headers.get('location')).toBe('http://app/login?error=x')
  })
})
