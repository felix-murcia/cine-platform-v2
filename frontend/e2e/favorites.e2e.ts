/**
 * Tests E2E de B4.1: favoritos UI.
 *
 * Cubre:
 * - Añadir favorito desde el detalle de una pelicula -> aparece en /favorites.
 * - Quitar favorito -> desaparece de /favorites.
 * - Sin sesion: el detalle redirige a /login.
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

import { login } from './support/login'

const API_URL = 'http://localhost:5000/api/v1'
const FRONTEND_URL = 'http://localhost:3001'

const E2E_MOVIE_ID = '11111111-1111-1111-1111-111111111111'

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
  const accessToken = await login(page)
  await resetFavorite(accessToken)

  // Detalle de la pelicula E2E (sesion rehidratada)
  await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)
  await expect(page.getByRole('heading', { name: 'E2E Stream Test' })).toBeVisible({
    timeout: 15000,
  })

  // Estado inicial determinista: la pelicula no esta favoritada.
  const like = page.getByRole('button', { name: 'Me gusta', exact: true })
  await expect(like).toBeVisible({ timeout: 15000 })

  // Aniadir a favoritos: el boton pasa a "Te gusta".
  await like.click()
  await expect(page.getByRole('button', { name: 'Te gusta', exact: true })).toBeVisible()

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

test('sin sesion: el detalle redirige a login', async ({ page }) => {
  // Aplicacion privada: ninguna ruta es accesible sin sesion (middleware).
  await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

  await expect(page).toHaveURL(`${FRONTEND_URL}/login`)
})
