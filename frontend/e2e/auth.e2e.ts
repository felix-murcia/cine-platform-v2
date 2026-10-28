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

test('desde el home se puede ir a la pagina de login', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: /iniciar sesi[oó]n/i }).first().click()
  await expect(page).toHaveURL(/.*\/login/)
})
