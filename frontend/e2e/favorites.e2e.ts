/**
 * Tests E2E de B4.1: favoritos UI.
 *
 * Cubre:
 * - Añadir favorito desde el detalle de una pelicula -> aparece en /favorites.
 * - Quitar favorito -> desaparece de /favorites.
 * - Sin sesion: el boton de favorito no aparece (se muestra "Iniciar sesion").
 *
 * Ejecuta en los 3 proyectos de playwright.config.ts:
 * - Desktop Chrome, Desktop Firefox, Pixel 5 movil.
 *
 * Requisitos previos (scripts/start_e2e.sh):
 * - Postgres en localhost:5432
 * - OAuth2 mock en localhost:9999/oauth2
 * - Backend en localhost:5000
 * - Frontend en localhost:3001
 * - Seed E2E ejecutado (pelicula 11111111-...-1111, usuario
 *   00000000-0000-4000-8000-000000000001).
 */

import { test, expect, type Page } from '@playwright/test'
import * as crypto from 'crypto'

const API_URL = 'http://localhost:5000/api/v1'
const FRONTEND_URL = 'http://localhost:3001'
const OAUTH2_URL = 'http://localhost:9999/oauth2'
const REDIRECT_URI = 'http://localhost:3001/auth/callback'
const CLIENT_ID = 'dev-client-id'

const E2E_MOVIE_ID = '11111111-1111-1111-1111-111111111111'

async function doLogin(page: Page): Promise<string> {
  const codeVerifier = crypto
    .randomBytes(32)
    .toString('base64url')
    .replace(/=/g, '')
  const codeChallenge = crypto
    .createHash('sha256')
    .update(codeVerifier)
    .digest('base64url')
    .replace(/=/g, '')
  const state = crypto.randomBytes(16).toString('base64url').replace(/=/g, '')
  let accessToken = ''

  const authRes = await fetch(
    `${OAUTH2_URL}/authorize?${new URLSearchParams({
      response_type: 'code',
      client_id: CLIENT_ID,
      redirect_uri: REDIRECT_URI,
      scope: 'openid profile email',
      code_challenge: codeChallenge,
      code_challenge_method: 'S256',
      state,
    })}`,
    { redirect: 'manual' },
  )
  expect(authRes.status).toBe(307)
  const code = new URL(authRes.headers.get('location') ?? '').searchParams.get('code')
  expect(code).toBeTruthy()
  if (!code) {
    throw new Error('OAuth2 authorize no devolvio code')
  }

  const tokenRes = await page.request.post(`${API_URL}/users/auth/token`, {
    params: { code, code_verifier: codeVerifier },
  })
  expect(tokenRes.status()).toBe(200)

  const setCookieHeaders = tokenRes.headers()['set-cookie'] ?? []
  const cookiesToSet = Array.isArray(setCookieHeaders) ? setCookieHeaders : [setCookieHeaders]
  const parsedCookies = cookiesToSet.map((header: string) => {
    const parts = header.split(';')
    const [nameValue] = parts[0].split('=')
    const [name, value] = [nameValue, parts[0].slice(nameValue.length + 1)]
    const attrs: Record<string, string> = {}
    parts.slice(1).forEach((p) => {
      const [k, v] = p.trim().split('=')
      if (k) attrs[k.toLowerCase()] = v ?? ''
    })
    // Token JWT de la cookie: se usa solo para el setup por API (resetFavorite),
    // no para las peticiones del navegador. En el navegador la sesion viaja en
    // la cookie, igual que en produccion.
    if (name === 'cine_access_token') {
      accessToken = value
    }
    return {
      name,
      value,
      domain: 'localhost',
      path: attrs.path ?? '/',
      httpOnly: attrs.httponly === 'true' || attrs.httponly === '',
      secure: false,
      sameSite: 'Lax' as 'Lax' | 'Strict' | 'None',
    }
  })
  await page.context().addCookies(parsedCookies)
  expect(accessToken).toBeTruthy()

  // Sin Authorization extra: el navegador usa la cookie de sesion como en
  // produccion (mismo site localhost:3001 -> localhost:5000, SameSite=Lax).
  // Las mutaciones pasan por apiClient, que anade X-CSRF-Token.

  const cookieNames = (await page.context().cookies()).map((c: { name: string }) => c.name)
  expect(cookieNames).toContain('cine_access_token')
  expect(cookieNames).toContain('cine_refresh_token')
  expect(cookieNames).toContain('cine_csrf_token')

  return accessToken
}

/**
 * Deja la pelicula E2E sin favorito antes del test.
 *
 * Se hace por API (setup deterministico) en vez de por UI: el estado previo
 * de la base de datos no debe depender de ejecuciones anteriores.
 *
 * Usa fetch de Node (sin cookie jar) para que la peticion se autentique solo
 * con Bearer y quede exenta de CSRF, como documenta require_csrf.
 */
async function resetFavorite(accessToken: string): Promise<void> {
  const res = await fetch(
    `${API_URL}/watchlist/favorites/me/movie/${E2E_MOVIE_ID}`,
    {
      method: 'DELETE',
      headers: { authorization: `Bearer ${accessToken}` },
    },
  )
  // 204 si existia, 404 si ya no estaba: ambos son estado valido.
  expect([204, 404]).toContain(res.status)
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

test('aniadir favorito desde detalle -> aparece en /favorites -> quitar -> desaparece', async ({ page }) => {
  const accessToken = await doLogin(page)
  await resetFavorite(accessToken)

  // Detalle de la pelicula E2E (sesion rehidratada)
  await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)
  await expect(page.getByRole('heading', { name: 'E2E Stream Test' })).toBeVisible({
    timeout: 15000,
  })

  // Estado inicial determinista: la pelicula no esta favoritada.
  await expect(page.getByRole('button', { name: /agregar a favoritos/i })).toBeVisible({
    timeout: 15000,
  })

  // Aniadir a favoritos. Tras el refetch, el boton pasa a "Quitar de favoritos".
  await page.getByRole('button', { name: /agregar a favoritos/i }).click()
  await expect(page.getByRole('button', { name: /quitar de favoritos/i })).toBeVisible()

  // Ir a /favorites: la pelicula debe aparecer (Playwright espera la
  // rehidratacion de sesion y el fetch de favoritos automaticamente).
  await page.goto(`${FRONTEND_URL}/favorites`)
  await expect(page.getByRole('heading', { name: 'E2E Stream Test' })).toBeVisible({
    timeout: 15000,
  })

  // Quitar desde /favorites: la invalidacion refetchea la lista y la
  // pelicula desaparece sin necesidad de recargar la pagina.
  await page.getByRole('button', { name: /quitar de favoritos/i }).click()
  await expect(page.getByText('No hay favoritos aún')).toBeVisible({
    timeout: 15000,
  })
})

test('sin sesion: detalle visible pero boton de favorito no aparece', async ({ page }) => {
  // Sin login: no hay cookies de sesion
  await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

  // Sin sesion el detalle es publico (R-27a), no se redirige a login
  await expect(page).not.toHaveURL(/.*\/login/, { timeout: 15000 })

  // No debe haber boton de favorito (accion privada)
  await expect(
    page.getByRole('button', { name: /agregar a favoritos/i })
  ).not.toBeVisible()
  await expect(
    page.getByRole('button', { name: /quitar de favoritos/i })
  ).not.toBeVisible()
})
