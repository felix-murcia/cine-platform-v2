/**
 * Tests E2E de B6: lista y formulario de comentarios en el detalle de pelicula.
 *
 * Alcance (commit 1 - lista; commit 2 - formulario):
 *  - GET /comments/movie/{movie_id} con total y username. Orden del backend:
 *    created_at.desc() (mas reciente primero).
 *  - Con sesion: ver comentarios, botones Editar/Borrar solo en el comentario
 *    del usuario autenticado, no en el de un usuario ajeno.
 *  - Con sesion: publicar comentario nuevo (POST /comments con CSRF), aparece
 *    en la lista y el textarea queda vacio. Textarea vacio -> boton deshabilitado.
 *  - Sin sesion: el detalle de pelicula requiere sesion (redirige a /login), por
 *    lo que no se expone ni la lista ni el formulario. El componente CommentList
 *    renderiza sin sesion (sin botones, sin formulario, mensaje de login) se
 *    cubre en el test unitario CommentList.test.tsx.
 *
 * Ejecuta en los 3 proyectos de playwright.config.ts:
 *  - Desktop Chrome, Desktop Firefox, Pixel 5 movil.
 *
 * Requisitos previos (scripts/start_e2e.sh):
 *  - Postgres en localhost:5436 (seed_e2e.py inserta pelicula + 2 comentarios)
 *  - OAuth2 mock en localhost:9999/oauth2
 *  - Backend en localhost:5000
 *  - Frontend en localhost:3001
 */

import { test, expect } from '@playwright/test'
import * as crypto from 'crypto'
import jwt from 'jsonwebtoken'

const E2E_MOVIE_ID = '11111111-1111-1111-1111-111111111111'

const API_URL = 'http://localhost:5000/api/v1'
const FRONTEND_URL = 'http://localhost:3001'
const OAUTH2_URL = 'http://localhost:9999/oauth2'
const REDIRECT_URI = 'http://localhost:3001/auth/callback'
const CLIENT_ID = 'dev-client-id'
const SECRET_KEY = process.env.SECRET_KEY ?? 'e2e-session-secret-key-change-in-ci'

function makeJwt(payload: Record<string, unknown>, expired = false): string {
  const now = expired ? 0 : 1_700_000_000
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

async function getCookie(page: Parameters<typeof test>[0]['page'], name: string): Promise<string | undefined> {
  const cookies = await page.context().cookies()
  const found = cookies.find((c) => c.name === name)
  return found?.value
}

/**
 * Login OAuth2 real (cookies de sesion en el navegador) usando el usuario
 * E2E ana@example.com (oauth-user-1), cuyo comentario esta seedado en la pelicula.
 */
async function doLogin(page: Parameters<typeof test>[0]['page']): Promise<void> {
  const codeVerifier = crypto.randomBytes(32).toString('base64url').replace(/=/g, '')
  const codeChallenge = crypto.createHash('sha256').update(codeVerifier).digest('base64url').replace(/=/g, '')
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
      sameSite: ((attrs.samesite as 'Lax' | 'Strict' | 'None') ?? 'Lax'),
    }
  })
  await page.context().addCookies(parsedCookies)
}

test.describe('Comentarios en detalle de pelicula (B6)', () => {
  test('sin sesion: redirige a /login (detalle protegido, no expone lista ni formulario)', async ({
    page,
  }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)
    await expect(page).toHaveURL(/.*\/login/)
  })

  test('con sesion de autor: ve comentarios, botones en el suyo, no en el ajeno', async ({
    page,
  }) => {
    await doLogin(page)

    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    // Los dos comentarios seedados (ana + otro) son visibles
    await expect(page.getByText('Gran pel\u00edcula')).toBeVisible()
    await expect(page.getByText('El creador merece cr\u00e9dito')).toBeVisible()

    // Comentario de ana (sesion actual, es el autor): ve Editar y Borrar.
    // Usa >=1 porque la BD compartida puede tener comentarios suyos de tests
    // previos; lo importante es que ve los botones en los suyos.
    const textoAna = page.getByText('Gran pel\u00edcula')
    const anaComentario = textoAna.locator('xpath=ancestor::div[1]')
    const editarAna = await anaComentario.locator('button', { name: 'Editar' }).count()
    const borrarAna = await anaComentario.locator('button', { name: 'Borrar' }).count()
    expect(editarAna).toBeGreaterThanOrEqual(1)
    expect(borrarAna).toBeGreaterThanOrEqual(1)

    // Comentario de usuario ajeno: NO ve botones (dentro de su propio comentario)
    const textoOtro = page.getByText('El creador merece cr\u00e9dito')
    const otroComentario = textoOtro.locator('xpath=ancestor::div[1]')
    await expect(otroComentario.locator('button', { name: 'Editar' })).toHaveCount(0)
    await expect(otroComentario.locator('button', { name: 'Borrar' })).toHaveCount(0)
  })

  test('con sesion: publicar comentario nuevo aparece en la lista y textarea queda vacio', async ({
    page,
  }) => {
    await doLogin(page)

    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    const textoNuevo = `Comentario nuevo E2E ${Date.now()}`

    await page.getByPlaceholder('Escribe tu comentario...').fill(textoNuevo)
    await page.getByRole('button', { name: /publicar/i }).click()

    // Aparece en la lista (orden del backend: mas reciente primero)
    await expect(page.getByText(textoNuevo)).toBeVisible()

    // El textarea queda vacio tras publicar
    await expect(page.getByPlaceholder('Escribe tu comentario...')).toHaveValue('')
  })

  test('con sesion: textarea vacio -> boton Publicar deshabilitado (no se envia)', async ({
    page,
  }) => {
    await doLogin(page)

    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    await expect(page.getByRole('button', { name: /publicar/i })).toBeDisabled()
  })
})
