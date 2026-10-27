import { test, expect } from '@playwright/test'

test('catalogo carga y muestra peliculas', async ({ page }) => {
  await page.goto('/catalog')
  await expect(page.locator('h1')).toContainText('Catálogo de Películas')
  // Espera a que cargue al menos una tarjeta de película o mensaje de vacío
  await expect(
    page.locator('.grid').or(page.locator('text=No hay películas disponibles'))
  ).toBeVisible({ timeout: 10000 })
})

test('navegar de catalogo a detalle de pelicula', async ({ page }) => {
  await page.goto('/catalog')
  // Si hay películas, hace clic en la primera
  const firstCard = page.locator('a[href^="/movies/"]').first()
  if ((await firstCard.count()) > 0) {
    await firstCard.click()
    await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })
    await expect(page.locator('[data-testid="video-player"]')).toBeVisible()
    await expect(page.locator('video')).toHaveAttribute('preload', 'none')
  }
})
