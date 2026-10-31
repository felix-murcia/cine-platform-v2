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

test('el home es publico y muestra el catalogo sin sesion', async ({ page }) => {
  await page.goto('/')
  await expect(page).not.toHaveURL(/.*\/login/)
  await expect(page.locator('h1')).toContainText('Películas')
})
