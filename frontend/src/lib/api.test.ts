import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'

const mockUseAuthStore = vi.hoisted(() =>
  Object.assign(vi.fn(() => ({ token: null })), {
    getState: () => ({ token: null }),
  })
)

vi.mock('@/stores/authStore', () => ({
  useAuthStore: mockUseAuthStore,
}))

import { apiClient } from '@/lib/api'

const originalFetch = globalThis.fetch

beforeEach(() => {
  vi.clearAllMocks()
  mockUseAuthStore.getState = () => ({ token: null, logout: vi.fn() })
})

afterEach(() => {
  globalThis.fetch = originalFetch
})

describe('apiClient', () => {
  it('obtiene lista de películas del catálogo', async () => {
    const mockResponse = {
      items: [
        { id: '1', title: 'Movie 1', poster: '/poster1.jpg', year: 2023, genre: 'Drama' },
        { id: '2', title: 'Movie 2', poster: '/poster2.jpg', year: 2022, genre: 'Comedia' },
      ],
      total: 2,
      limit: 20,
      offset: 0,
    }

    globalThis.fetch = vi.fn(() =>
      Promise.resolve(new Response(JSON.stringify(mockResponse), { status: 200 }))
    ) as any

    const result = await apiClient.get<typeof mockResponse>('/catalog/movies?limit=20&offset=0')

    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/catalog/movies'),
      expect.objectContaining({ method: 'GET' })
    )
    expect(result.items).toHaveLength(2)
    expect(result.items[0].title).toBe('Movie 1')
  })

  it('obtiene lista de continuar viendo para un usuario', async () => {
    const mockResponse = [
      {
        id: 'p1',
        user_id: 'u1',
        media_type: 'movie',
        media_id: 'm1',
        position: 300,
        duration: 3600,
        is_completed: false,
        watch_count: 2,
      },
    ]

    globalThis.fetch = vi.fn(() =>
      Promise.resolve(new Response(JSON.stringify(mockResponse), { status: 200 }))
    ) as any

    const result = await apiClient.get<typeof mockResponse>(
      '/player/continue-watching/me'
    )

    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/player/continue-watching/me'),
      expect.objectContaining({ method: 'GET' })
    )
    expect(result).toHaveLength(1)
    expect(result[0].position).toBe(300)
    expect(result[0].media_id).toBe('m1')
  })

  it('obtiene favoritos de un usuario', async () => {
    const mockResponse = [
      { id: 'f1', user_id: 'u1', media_type: 'movie', media_id: 'm1', created_at: '2024-01-01T00:00:00Z' },
    ]

    globalThis.fetch = vi.fn(() =>
      Promise.resolve(new Response(JSON.stringify(mockResponse), { status: 200 }))
    ) as any

    const result = await apiClient.get<typeof mockResponse>(
      '/watchlist/favorites/u1'
    )

    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/watchlist/favorites/u1'),
      expect.objectContaining({ method: 'GET' })
    )
    expect(result).toHaveLength(1)
    expect(result[0].media_id).toBe('m1')
  })

  it('agrega un favorito', async () => {
    const mockResponse = { id: 'f1', user_id: 'u1', media_type: 'movie', media_id: 'm2' }

    globalThis.fetch = vi.fn(() =>
      Promise.resolve(new Response(JSON.stringify(mockResponse), { status: 201 }))
    ) as any

    const result = await apiClient.post<typeof mockResponse>(
      '/watchlist/favorites',
      { media_type: 'movie', media_id: 'm2' }
    )

    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/watchlist/favorites'),
      expect.objectContaining({ method: 'POST', body: JSON.stringify({ media_type: 'movie', media_id: 'm2' }) })
    )
    expect(result.media_id).toBe('m2')
  })

  it('elimina un favorito', async () => {
    globalThis.fetch = vi.fn(() =>
      Promise.resolve(new Response(null, { status: 204 }))
    ) as any

    await apiClient.delete('/watchlist/favorites/u1/movie/m1')

    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining('/watchlist/favorites/u1/movie/m1'),
      expect.objectContaining({ method: 'DELETE' })
    )
  })

  it('al fallar el refresh limpia la pista de sesion y no recarga /login', async () => {
    document.cookie = 'cine_csrf_token=stale; path=/'
    const replace = vi.fn()
    vi.stubGlobal('location', { pathname: '/login', search: '', replace })

    const fetchMock = vi
      .fn()
      // GET /users/auth/me -> 401 (hay pista de sesion)
      .mockResolvedValueOnce(new Response('', { status: 401 }))
      // POST /users/auth/refresh -> 401
      .mockResolvedValueOnce(new Response('', { status: 401 }))
      // Reintento del refresh -> 401
      .mockResolvedValueOnce(new Response('', { status: 401 }))
      // Segunda peticion: ya no debe intentar refresh
      .mockResolvedValueOnce(new Response('', { status: 401 }))
    globalThis.fetch = fetchMock as any

    await expect(apiClient.get('/users/auth/me')).rejects.toThrow()
    await expect(apiClient.get('/catalog/movies')).rejects.toThrow()

    expect(replace).not.toHaveBeenCalled()
    expect(document.cookie).not.toContain('cine_csrf_token')
    // 1 GET + 2 intentos de refresh + 1 GET: no hay bucle.
    expect(fetchMock).toHaveBeenCalledTimes(4)
  })

  it('si otra pestaña ha rotado el refresh, reintenta una vez y conserva la sesion', async () => {
    document.cookie = 'cine_csrf_token=t; path=/'
    const replace = vi.fn()
    vi.stubGlobal('location', { pathname: '/', search: '', replace })

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response('', { status: 401 }))
      // La otra pestaña gano la rotacion
      .mockResolvedValueOnce(new Response('', { status: 401 }))
      // Reintento con la cookie nueva
      .mockResolvedValueOnce(new Response('{}', { status: 200 }))
      .mockResolvedValueOnce(new Response('{"ok":true}', { status: 200 }))
    globalThis.fetch = fetchMock as any
    // Modulo nuevo: el estado del refresh no se hereda de otros tests.
    vi.resetModules()
    const { apiClient: cliente } = await import('./api')

    await expect(cliente.get('/users/auth/me')).resolves.toEqual({ ok: true })
    expect(replace).not.toHaveBeenCalled()
    expect(fetchMock).toHaveBeenCalledTimes(4)
  })
})
