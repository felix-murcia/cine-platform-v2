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

import { test, expect, type Page } from '@playwright/test'
import jwt from 'jsonwebtoken'

import { login } from './support/login'

const FRONTEND_URL = 'http://localhost:3001'

async function getCookie(page: Page, name: string): Promise<string | undefined> {
  const cookies = await page.context().cookies()
  const found = cookies.find((c) => c.name === name)
  return found?.value
}

/**
 * Email del usuario en sesion, decodificado del JWT de la cookie
 * cine_access_token. Evita acoplar el test al usuario concreto que devuelva
 * el mock OAuth2.
 */
async function sessionEmail(page: Page): Promise<string> {
  const token = await getCookie(page, 'cine_access_token')
  expect(token).toBeTruthy()
  const decoded = jwt.decode(token!) as { email?: string } | null
  expect(decoded).not.toBeNull()
  expect(decoded!.email).toBeTruthy()
  return decoded!.email!
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

test('perfil visible tras login y sigue visible al recargar (F5)', async ({ page }) => {
  await login(page)

  const email = await sessionEmail(page)

  await page.goto(`${FRONTEND_URL}/profile`)

  // El perfil se muestra (rehidratacion desde /users/auth/me al montar)
  await expect(page.getByText(email)).toBeVisible()

  // Recargar la pagina: el perfil debe seguir visible sin re-login
  await page.reload()

  await expect(page.getByText(email)).toBeVisible()
})
