import { apiClient } from '@/lib/api'
import { useAuthStore } from '@/stores/authStore'

/** Cookie no httpOnly con el token CSRF que exige el backend en mutaciones. */
const CSRF_COOKIE = 'cine_csrf_token'

/** Claves de estado OAuth almacenadas en el navegador (PKCE). */
const OAUTH_STATE_KEYS = ['cine_oauth_state', 'cine_pkce_verifier']

function readCookie(name: string): string | null {
  const raw = document.cookie
    .split('; ')
    .find((row) => row.startsWith(`${name}=`))
  return raw ? raw.slice(name.length + 1) : null
}

function clearOAuthState(): void {
  for (const key of OAUTH_STATE_KEYS) {
    sessionStorage.removeItem(key)
    localStorage.removeItem(key)
  }
}

/**
 * Cierra la sesion de forma completa.
 *
 * El backend es quien borra las cookies httpOnly (`cine_access_token`,
 * `cine_refresh_token`) y revoca el refresh token en PostgreSQL. Limpiar solo
 * el store de Zustand deja la sesion viva en el servidor: al recargar, el
 * usuario vuelve a estar autenticado.
 */
export async function performLogout(): Promise<void> {
  const csrfToken = readCookie(CSRF_COOKIE)
  try {
    await apiClient.post(
      '/users/auth/logout',
      {},
      { headers: csrfToken ? { 'X-CSRF-Token': csrfToken } : {} }
    )
  } catch (error) {
    console.warn('No se pudo revocar la sesion en el backend:', error)
  } finally {
    useAuthStore.getState().logout()
    clearOAuthState()
  }
}
