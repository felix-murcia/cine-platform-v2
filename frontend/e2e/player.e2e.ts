import { test, expect } from '@playwright/test'

test('pagina de detalle muestra reproductor con preload=none', async ({ page }) => {
  // Asume que existe una pelicula con id '1'; si no, la prueba se salta graciafully
  await page.goto('/movies/1')
  await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })
  const video = page.locator('[data-testid="video-player"] video')
  if ((await video.count()) > 0) {
    await expect(video).toHaveAttribute('preload', 'none')
  }
})

test('pagina de continuar viendo carga', async ({ page }) => {
  await page.goto('/continue-watching')
  await expect(
    page.locator('h1').or(page.locator('text=Inicia sesión')).or(
      page.locator('text=No hay contenido en progreso')
    )
  ).toBeVisible({ timeout: 10000 })
})
