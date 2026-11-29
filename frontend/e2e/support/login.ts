import { expect, type Page } from '@playwright/test'

const FRONTEND_URL = 'http://localhost:3001'

/**
 * Login por el flujo BFF real (ADR-021): el backend genera el PKCE, el mock
 * OAuth2 redirige a /auth/callback y el backend fija las cookies de sesión.
 * Devuelve el access token, solo para preparar datos por API.
 */
export async function login(page: Page): Promise<string> {
  const res = await page.request.post(`${FRONTEND_URL}/api/v1/users/auth/login-url`)
  expect(res.status()).toBe(200)
  const { authorization_url } = await res.json()

  await page.goto(authorization_url)
  await page.waitForURL(`${FRONTEND_URL}/`)

  const cookies = await page.context().cookies(`${FRONTEND_URL}/api/v1/users/auth/refresh`)
  const names = cookies.map((c) => c.name)
  expect(names).toEqual(
    expect.arrayContaining(['cine_access_token', 'cine_refresh_token', 'cine_csrf_token']),
  )
  return cookies.find((c) => c.name === 'cine_access_token')!.value
}
