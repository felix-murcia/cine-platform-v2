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

import { login } from './support/login'

const API_URL = 'http://localhost:5000/api/v1'
const FRONTEND_URL = 'http://localhost:3001'

const E2E_MOVIE_ID = '11111111-1111-1111-1111-111111111111'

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
  const accessToken = await login(page)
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
