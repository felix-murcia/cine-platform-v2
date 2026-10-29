/**
 * Tests E2E de B4.2: perfil y rehidratacion de sesion.
 *
 * Cubre:
 * - /profile visible tras login con cookies reales.
 * - Recargar la pagina (F5): el perfil sigue visible sin re-login,
 *   gracias a la rehidratacion desde GET /users/auth/me.
 *
 * Ejecuta en los 3 proyectos de playwright.config.ts:
 * - Desktop Chrome, Desktop Firefox, Pixel 5 movil.
 *
 * Requisitos previos (scripts/start_e2e.sh):
 * - Postgres en localhost:5432
 * - OAuth2 mock en localhost:9999/oauth2
 * - Backend en localhost:5000
 * - Frontend en localhost:3001
 */

import { test, expect } from '@playwright/test'
import * as crypto from 'crypto'
import jwt from 'jsonwebtoken'

const API_URL = 'http://localhost:5000/api/v1'
const FRONTEND_URL = 'http://localhost:3001'
const OAUTH2_URL = 'http://localhost:9999/oauth2'
const REDIRECT_URI = 'http://localhost:3001/auth/callback'
const CLIENT_ID = 'dev-client-id'

async function getCookie(page: Parameters<typeof test>[0]['page'], name: string): Promise<string | undefined> {
  const cookies = await page.context().cookies()
  const found = cookies.find((c) => c.name === name)
  return found?.value
}

/**
 * Email del usuario en sesion, decodificado del JWT de la cookie
 * cine_access_token. Evita acoplar el test al usuario concreto que devuelva
 * el mock OAuth2.
 */
async function sessionEmail(page: Parameters<typeof test>[0]['page']): Promise<string> {
  const token = await getCookie(page, 'cine_access_token')
  expect(token).toBeTruthy()
  const decoded = jwt.decode(token!) as { email?: string } | null
  expect(decoded).not.toBeNull()
  expect(decoded!.email).toBeTruthy()
  return decoded!.email!
}

/**
 * Login OAuth2 sin navegacion cross-origin del navegador.
 * Fija las 3 cookies de sesion en el contexto del navegador.
 */
async function doLogin(page: Parameters<typeof test>[0]['page']): Promise<void> {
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
    return {
      name,
      value,
      domain: 'localhost',
      path: attrs.path ?? '/',
      httpOnly: attrs.httponly === 'true' || attrs.httponly === '',
      secure: attrs.secure === 'true',
      sameSite: (attrs.samesite as 'Lax' | 'Strict' | 'None') ?? 'Lax',
    }
  })
  await page.context().addCookies(parsedCookies)

  const cookieNames = (await page.context().cookies()).map((c) => c.name)
  expect(cookieNames).toContain('cine_access_token')
  expect(cookieNames).toContain('cine_refresh_token')
  expect(cookieNames).toContain('cine_csrf_token')
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

test('perfil visible tras login y sigue visible al recargar (F5)', async ({ page }) => {
  await doLogin(page)

  const email = await sessionEmail(page)

  await page.goto(`${FRONTEND_URL}/profile`)

  // El perfil se muestra (rehidratacion desde /users/auth/me al montar)
  await expect(page.getByText(email)).toBeVisible()

  // Recargar la pagina: el perfil debe seguir visible sin re-login
  await page.reload()

  await expect(page.getByText(email)).toBeVisible()
})
