import { useAuthStore } from '@/stores/authStore'

const API_URL = process.env.NEXT_PUBLIC_API_URL || '/api/v1'

const MUTATING_METHODS = new Set(['POST', 'PUT', 'PATCH', 'DELETE'])

export interface ApiClient {
  get<T>(path: string, init?: RequestInit): Promise<T>
  post<T>(path: string, body?: unknown, init?: RequestInit): Promise<T>
  delete<T>(path: string, init?: RequestInit): Promise<T>
  put<T>(path: string, body?: unknown, init?: RequestInit): Promise<T>
  patch<T>(path: string, body?: unknown, init?: RequestInit): Promise<T>
}

/** Rutas de autenticacion que no deben pasar por el interceptor de refresh. */
const AUTH_PATHS = [
  '/auth/refresh',
  '/auth/logout',
  '/users/auth/refresh',
  '/users/auth/logout',
]

function esRutaAuth(path: string): boolean {
  // Las peticiones pueden ir con prefijo /api/v1 (proxy en dev) o sin él.
  const normalized = path.replace(/^\/api\/v1/, '')
  return AUTH_PATHS.some((p) => normalized.startsWith(p))
}

/** Lee el valor de una cookie por nombre (navegador). */
function getCookie(name: string): string | undefined {
  if (typeof document === 'undefined') {
    return undefined
  }
  const value = `; ${document.cookie}`
  const parts = value.split(`; ${name}=`)
  if (parts.length === 2) {
    return parts.pop()?.split(';').shift()
  }
  return undefined
}

/** Estado del refresh: evita llamadas concurrentes a /auth/refresh. */
let refreshInFlight: Promise<void> | null = null
let refreshFailed = false

/**
 * Borra la cookie-pista de sesion (CSRF) cuando el refresh falla.
 *
 * Sin esto, una cookie CSRF huerfana (p. ej. tras perder la sesion en el
 * servidor) mantiene `hasSessionHint()` en true para siempre y cada montaje
 * del layout vuelve a intentar refrescar y a redirigir a /login, produciendo
 * un bucle de recarga.
 */
function clearSessionHint(): void {
  if (typeof document === 'undefined') {
    return
  }
  document.cookie =
    'cine_csrf_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT'
}

/**
 * Indica si hay una sesion que intentar refrescar.
 *
 * Sin sesion, un 401 es la respuesta normal de una ruta privada y no debe
 * redirigir a /login: las rutas de lectura son publicas (R-27). La cookie
 * CSRF es legible desde JS y se fija junto con la sesion, asi que sirve de
 * pista; el store cubre el caso de sesion ya rehidratada.
 */
function hasSessionHint(): boolean {
  return !!useAuthStore.getState().user || !!getCookie('cine_csrf_token')
}

const REFRESH_RETRY_MS = 500

function postRefresh(): Promise<Response> {
  return fetch(`${API_URL}/users/auth/refresh`, {
    method: 'POST',
    credentials: 'include',
  })
}

async function refreshSession(): Promise<void> {
  if (refreshInFlight) {
    return refreshInFlight
  }
  refreshInFlight = (async () => {
    try {
      let res = await postRefresh()
      if (res.status === 401) {
        // Otra pestaña puede haber rotado el token: se reintenta con la cookie
        // que haya dejado.
        await new Promise((resolve) => setTimeout(resolve, REFRESH_RETRY_MS))
        res = await postRefresh()
      }
      if (!res.ok) {
        throw new Error(`Refresh failed ${res.status}`)
      }
      refreshFailed = false
    } catch {
      refreshFailed = true
      const authStore = useAuthStore.getState()
      authStore.logout()
      clearSessionHint()
      // No navegar si ya estamos en /login: recargar la misma pagina con el
      // refresh ya fallido provoca un bucle infinito de peticiones.
      if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
        const current = `${window.location.pathname}${window.location.search}`
        window.location.replace(`/login?redirect=${encodeURIComponent(current)}`)
      }
    } finally {
      refreshInFlight = null
    }
  })()
  return refreshInFlight
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method || 'GET').toUpperCase()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(init.headers as Record<string, string>),
  }

  // CSRF double-submit: enviar el token de la cookie cine_csrf_token en
  // cabecera X-CSRF-Token para peticiones mutantes. Si no hay cookie de
  // sesion (Swagger, Bearer puro, scripts), no se añade la cabecera y el
  // backend no exige CSRF.
  if (MUTATING_METHODS.has(method)) {
    const csrfToken = getCookie('cine_csrf_token')
    if (csrfToken) {
      headers['X-CSRF-Token'] = csrfToken
    }
  }

  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    method,
    headers,
    credentials: 'include',
  })

  // Interceptor de refresh (Fase 8, Opcion A1): ante 401 en rutas no-auth,
  // llamar a /auth/refresh una vez y reintentar la peticion original.
  if (
    res.status === 401 &&
    !esRutaAuth(path) &&
    !refreshFailed &&
    hasSessionHint()
  ) {
    await refreshSession()
    if (!refreshFailed) {
      const retry = await fetch(`${API_URL}${path}`, {
        ...init,
        method,
        headers,
        credentials: 'include',
      })
      if (retry.ok) {
        if (retry.status === 204) {
          return undefined as T
        }
        return retry.json()
      }
      // Si el reintento tambien falla, seguir con el manejo de error abajo.
      const body = await retry.text().catch(() => '')
      throw new Error(`API error ${retry.status}: ${body}`)
    }
    // refresh falló: refreshSession ya limpio authStore y redirigió.
    throw new Error(`API error 401: sesion expirada`)
  }

  if (!res.ok) {
    const body = await res.text().catch(() => '')
    throw new Error(`API error ${res.status}: ${body}`)
  }
  if (res.status === 204) {
    return undefined as T
  }
  return res.json()
}

export const apiClient: ApiClient = {
  get: <T>(path: string, init?: RequestInit) => request<T>(path, { ...init, method: 'GET' }),
  post: <T>(path: string, body?: unknown, init?: RequestInit) =>
    request<T>(path, { ...init, method: 'POST', body: body ? JSON.stringify(body) : undefined }),
  put: <T>(path: string, body?: unknown, init?: RequestInit) =>
    request<T>(path, { ...init, method: 'PUT', body: body ? JSON.stringify(body) : undefined }),
  patch: <T>(path: string, body?: unknown, init?: RequestInit) =>
    request<T>(path, { ...init, method: 'PATCH', body: body ? JSON.stringify(body) : undefined }),
  delete: <T>(path: string, init?: RequestInit) => request<T>(path, { ...init, method: 'DELETE' }),
}
