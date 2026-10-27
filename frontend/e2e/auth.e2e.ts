import { test, expect } from '@playwright/test'

test('pagina de login carga y muestra boton de Google', async ({ page }) => {
  await page.goto('/login')
  await expect(
    page.getByRole('button', { name: /iniciar sesi[oó]n con google/i })
  ).toBeVisible()
})

test('home redirige a login cuando no esta autenticado', async ({ page }) => {
  await page.goto('/')
  await expect(
    page.getByRole('button', { name: /iniciar sesi[oó]n con google/i }).or(
      page.locator('text=Iniciar sesión con Google')
    )
  ).toBeVisible({ timeout: 10000 })
})
