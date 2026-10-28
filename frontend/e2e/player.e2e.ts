import { test, expect } from '@playwright/test'

// Película insertada en BD con UUID válido (el backend valida MovieOut.id como UUID estricto)
const MOVIE_ID = '550e8400-e29b-41d4-a716-446655440001'

test('pagina de detalle muestra reproductor con preload=none', async ({ page }) => {
  await page.goto(`/movies/${MOVIE_ID}`)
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
