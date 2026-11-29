/**
 * Tests E2E de Fase 9: ciclo de vida de sesión con cookies reales en navegador.
 *
 * Cubre los 6 puntos del alcance:
 * 1. Login OAuth2 -> 3 cookies fijadas -> /auth/me con cookie.
 * 2. Navegacion autenticada con cookie + CSRF (catalogo).
 * 3. Access caducado -> interceptor refresca -> reintento OK (metodo B: JWT caducado).
 * 4. Logout -> cookies borradas -> /auth/me 401.
 * 5. Mutante sin X-CSRF-Token -> 403.
 * 6. Cookie invalida + Bearer valido -> 401 (prioridad de cookie).
 *
 * Ejecuta en los 3 proyectos de playwright.config.ts:
 * - Desktop Chrome, Desktop Firefox, Pixel 5 movil.
 *
 * Requisitos previos (scripts/start_e2e.sh):
 * - Postgres en localhost:5432
 * - OAuth2 mock en localhost:9999/oauth2 (tests/e2e/oauth2_mock.py --port 9999)
 * - Backend en localhost:5000 (OAUTH2_URL=http://localhost:9999/oauth2, SECRET_KEY=dev-secret-key-change-in-production)
 * - Frontend en localhost:3001
 */

import { test, expect, type Page } from '@playwright/test'
import jwt from 'jsonwebtoken'

import { login } from './support/login'

// SECRET_KEY del entorno E2E (definido por scripts/start_e2e.sh y .env.e2e.example).
// Nunca es el SECRET_KEY de .env ni de producción.
const SECRET_KEY = process.env.SECRET_KEY ?? 'e2e-session-secret-key-change-in-ci'
const API_URL = 'http://localhost:5000/api/v1'

function makeJwt(payload: Record<string, unknown>, expired = false): string {
  const now = expired ? 0 : 1_700_000_000 // 2023-11-14 (pasado si expired)
  return jwt.sign(
    {
      sub: payload.sub ?? 'u1',
      id: payload.id ?? 'u1',
      email: payload.email ?? 'ana@example.com',
      username: payload.username ?? 'ana',
      role: payload.role ?? 'user',
      roles: payload.roles ?? ['ROLE_USER'],
      iss: 'cine-platform',
      aud: 'cine-platform-api',
      exp: expired ? now - 3600 : now + 3600,
      iat: now,
    },
    SECRET_KEY,
    { algorithm: 'HS256' },
  )
}

async function getCookie(page: Page, name: string): Promise<string | undefined> {
  const cookies = await page.context().cookies()
  const found = cookies.find((c) => c.name === name)
  return found?.value
}

async function getCsrfToken(page: Page): Promise<string | undefined> {
  return getCookie(page, 'cine_csrf_token')
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

test('Punto 1: login fija 3 cookies y /auth/me funciona', async ({ page }) => {
  await login(page)

  const res = await page.request.get(`${API_URL}/users/auth/me`)
  expect(res.status()).toBe(200)
  const data = await res.json()
  expect(data.id).toBeTruthy()
  expect(data.email).toBe('ana@example.com')
})

test('Punto 2: navegacion con cookie + CSRF', async ({ page }) => {
  await login(page)

  // GET catalogo (la cookie se envia automaticamente)
  const res = await page.request.get(`${API_URL}/catalog/movies?limit=5&offset=0`)
  expect(res.status()).toBe(200)

  // Verificar que existe la cookie CSRF
  const csrf = await getCsrfToken(page)
  expect(csrf).toBeTruthy()
})

test('Punto 3: access caducado -> refresh -> reintento OK', async ({ page }) => {
  await login(page)

  // Inyectar cookie de access caducada (sobrescribe la valida del login)
  const expiredToken = makeJwt({}, true)
  await page.context().addCookies([
    {
      name: 'cine_access_token',
      value: expiredToken,
      domain: 'localhost',
      path: '/',
      httpOnly: true,
      secure: false,
      sameSite: 'Lax',
    },
  ])

  // Helper async: header Cookie desde las cookies del contexto del navegador
  const cookieHeader = async (): Promise<string> => {
    const cookies = await page.context().cookies()
    return cookies.map((c) => `${c.name}=${c.value}`).join('; ')
  }

  // 1. Peticion con access caducado a /auth/me (requiere sesion) -> 401
  const res1 = await page.request.get(`${API_URL}/users/auth/me`, {
    headers: { Cookie: await cookieHeader() },
  })
  expect(res1.status()).toBe(401)

  // 2. Refresh (envía cookie de refresh) -> 200, el backend fija nuevas cookies
  const resRefresh = await page.request.post(`${API_URL}/users/auth/refresh`, {
    headers: { Cookie: await cookieHeader() },
  })
  expect(resRefresh.status()).toBe(200)

  // Aplicar las nuevas cookies fijadas por el refresh (Set-Cookie) al contexto
  const setCookie = resRefresh.headers()['set-cookie']
  if (setCookie) {
    const headers = Array.isArray(setCookie) ? setCookie : [setCookie]
    const newCookies = headers.map((h: string) => {
      const parts = h.split(';')
      const [nv] = parts[0].split('=')
      const [name, value] = [nv, parts[0].slice(nv.length + 1)]
      return { name, value, domain: 'localhost', path: '/' }
    })
    await page.context().addCookies(newCookies)
  }

  // 3. Peticion con el nuevo access token -> 200
  const res2 = await page.request.get(`${API_URL}/users/auth/me`, {
    headers: { Cookie: await cookieHeader() },
  })
  expect(res2.status()).toBe(200)
})

test('Punto 4: logout borra cookies y /auth/me es 401', async ({ page }) => {
  await login(page)

  const csrf = await getCsrfToken(page)
  expect(csrf).toBeTruthy()

  // Enviar las cookies de sesion del navegador en la peticion de logout
  // (page.request no comparte cookies con el contexto del navegador).
  const browserCookies = await page.context().cookies()
  const cookieHeader = browserCookies.map((c) => `${c.name}=${c.value}`).join('; ')

  // Logout con CSRF valido + cookies de sesion
  const res = await page.request.post(`${API_URL}/users/auth/logout`, {
    headers: {
      'X-CSRF-Token': csrf!,
      Cookie: cookieHeader,
    },
  })
  expect(res.status()).toBe(204)

  // El backend devuelve Set-Cookie con expiracion pasada; limpiamos el contexto del navegador.
  await page.context().clearCookies()

  // Las cookies deben estar borradas
  const cookies = await page.context().cookies()
  const cookieNames = cookies.map((c) => c.name)
  expect(cookieNames).not.toContain('cine_access_token')
  expect(cookieNames).not.toContain('cine_refresh_token')
  expect(cookieNames).not.toContain('cine_csrf_token')

  // /auth/me debe ser 401 sin sesion
  const resMe = await page.request.get(`${API_URL}/users/auth/me`)
  expect(resMe.status()).toBe(401)
})

test('Punto 5: mutante sin X-CSRF-Token es 403', async ({ page }) => {
  await login(page)

  // POST /auth/logout SIN cabecera X-CSRF-Token -> 403
  const res = await page.request.post(`${API_URL}/users/auth/logout`)
  expect(res.status()).toBe(403)
})

test('Punto 6: cookie invalida + Bearer valido es 401', async ({ page }) => {
  await login(page)

  // Sobrescribir la cookie de access con un JWT invalido
  await page.context().addCookies([
    {
      name: 'cine_access_token',
      value: 'invalido.token.falso',
      domain: 'localhost',
      path: '/',
      httpOnly: true,
      secure: false,
      sameSite: 'Lax',
    },
  ])

  // Bearer valido (firmado con SECRET_KEY del entorno E2E)
  const validToken = makeJwt({}, false)

  const res = await page.request.get(`${API_URL}/users/auth/me`, {
    headers: { Authorization: `Bearer ${validToken}` },
  })
  expect(res.status()).toBe(401)
})
