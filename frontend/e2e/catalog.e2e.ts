import { test, expect } from '@playwright/test'

test.describe('catalogo y detalle sin sesion (lectura publica, R-27)', () => {
  test('catalogo carga y muestra peliculas', async ({ page }) => {
    await page.goto('/catalog')
    await expect(page.locator('h1')).toContainText('Películas')
    // Espera a que cargue al menos una tarjeta de película o mensaje de vacío
    await expect(
      page.locator('.grid').or(page.locator('text=No hay películas disponibles'))
    ).toBeVisible({ timeout: 10000 })
  })

  test('detalle de pelicula es visible y pide sesion para reproducir', async ({ page }) => {
    await page.goto('/catalog')
    const firstCard = page.locator('a[href^="/movies/"]').first()
    await expect(firstCard).toBeVisible({ timeout: 10000 })
    await firstCard.click()

    await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })
    // Sin sesion se ve la ficha, pero no el reproductor.
    await expect(
      page.locator('text=Inicia sesión para reproducir este contenido.')
    ).toBeVisible({ timeout: 10000 })
    await expect(page.locator('[data-testid="video-player"]')).toHaveCount(0)
  })
})

test.describe('catalogo y detalle con sesion', () => {
  test.use({ storageState: 'e2e/.auth/ana.json' })

  test('navegar de catalogo a detalle reproduce el contenido', async ({ page }) => {
    await page.goto('/catalog')
    const firstCard = page.locator('a[href^="/movies/"]').first()
    await expect(firstCard).toBeVisible({ timeout: 10000 })
    await firstCard.click()

    await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })
    await expect(page.locator('[data-testid="video-player"]')).toBeVisible()
    await expect(page.locator('video')).toHaveAttribute('preload', 'none')
  })
})
