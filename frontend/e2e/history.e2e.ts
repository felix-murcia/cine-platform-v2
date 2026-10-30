/**
 * Tests E2E de B4.3: historial de reproduccion UI (/history).
 *
 * Cubre:
 * - Una entrada de historial (seed por API) aparece en /history con titulo,
 *   fecha (formateada en hora local) y link a detalle /movies/[id].
 *
 * Ejecuta en los 3 proyectos de playwright.config.ts:
 * - Desktop Chrome, Desktop Firefox, Pixel 5 movil.
 * La suite E2E corre serializada (workers: 1, fullyParallel: false), por lo
 * los 3 navegadores se ejecutan uno tras otro y no hay carreras por el
 * usuario E2E compartido.
 *
 * Requisitos previos (scripts/start_e2e.sh):
 * - Postgres en localhost:5436 (entorno E2E, DB separada).
 * - OAuth2 mock en localhost:9999/oauth2.
 * - Backend en localhost:5000.
 * - Frontend en localhost:3001.
 * - Seed E2E ejecutado (pelicula 11111111-...-1111, usuario
 *   00000000-0000-4000-8000-000000000001).
 *
 * Nota: no se simula reproduccion real (flaky por concurrencia). Se inserta
 * una entrada de historial por API (Bearer puro, exenta de CSRF) y se verifica
 * que aparece en /history. Las aserciones usan count() >= 1 para ser
 * resistentes a entradas de historial que ya pudieran existir del usuario
 * compartido en ejecuciones previas (no hay endpoint de borrado de historial;
 * eso es otro bloque).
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

  const cookieNames = (await page.context().cookies()).map((c: { name: string }) => c.name)
  expect(cookieNames).toContain('cine_access_token')
  expect(cookieNames).toContain('cine_refresh_token')
  expect(cookieNames).toContain('cine_csrf_token')

  return accessToken
}

/**
 * Inserta una entrada de historial por API (Bearer puro, sin cookie de sesion,
 * con lo que require_csrf salta la validacion CSRF). Usa fetch de Node para
 * no portar las cookies del contexto del navegador a esta peticion de setup.
 */
async function seedWatchHistory(accessToken: string): Promise<void> {
  const res = await fetch(
    `${API_URL}/watchlist/history?media_type=movie&media_id=${E2E_MOVIE_ID}&duration_watched=1200`,
    {
      method: 'POST',
      headers: { authorization: `Bearer ${accessToken}` },
    },
  )
  expect(res.status).toBe(201)
}

test('entrada de historial seed por API aparece en /history con fecha y link a detalle', async ({
  page,
}) => {
  const accessToken = await doLogin(page)
  await seedWatchHistory(accessToken)

  await page.goto(`${FRONTEND_URL}/history`)
  await expect(
    page.getByRole('heading', { name: /historial de reproduccion/i }),
  ).toBeVisible({ timeout: 15000 })

  // La pelicula vista aparece con su titulo (>= 1 por entradas previas).
  await expect(page.getByText('E2E Stream Test').first()).toBeVisible({
    timeout: 15000,
  })

  // Fecha formateada en hora local (>= 1 por entradas previas).
  await expect(
    page.locator('text=/\\d{2}\\/\\d{2}\\/\\d{4}/').first(),
  ).toBeVisible({ timeout: 15000 })

  // Link a detalle de la pelicula (>= 1; se comprueba el primero).
  await expect(
    page.getByRole('link', { name: /ver detalle/i }).first(),
  ).toHaveAttribute('href', `/movies/${E2E_MOVIE_ID}`)
})
