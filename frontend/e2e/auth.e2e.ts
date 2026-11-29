import { test, expect } from '@playwright/test'

test('pagina de login carga y muestra boton de inicio de sesion', async ({ page }) => {
  await page.goto('/login')
  await expect(
    page.getByRole('button', { name: /iniciar sesi[oó]n/i })
  ).toBeVisible()
})

test('pagina de login no hace referencia a Google', async ({ page }) => {
  await page.goto('/login')
  await expect(
    page.getByText(/google/i)
  ).not.toBeVisible()
})

// Aplicacion privada: sin sesion, toda ruta lleva al login.
for (const ruta of [
  '/',
  '/catalog',
  '/movies/11111111-1111-1111-1111-111111111111',
  '/continue-watching',
  '/admin/catalog',
]) {
  test(`sin sesion, ${ruta} redirige al login`, async ({ page }) => {
    await page.goto(ruta)
    await expect(page).toHaveURL(/\/login$/)
  })
}
