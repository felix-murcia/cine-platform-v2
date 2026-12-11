import { test, expect } from '@playwright/test'

test.describe('catalogo y detalle con sesion', () => {
  test.use({ storageState: 'e2e/.auth/ana.json' })

  test('navegar de catalogo a detalle reproduce el contenido', async ({ page }) => {
    await page.goto('/catalog')
    const firstCard = page.locator('a[href^="/movies/"]').first()
    await expect(firstCard).toBeVisible({ timeout: 10000 })
    await firstCard.click()

    await expect(page).toHaveURL(/\/movies\//)
    await expect(page.locator('[data-testid="video-player"]')).toBeAttached({ timeout: 10000 })
    await expect(page.locator('video')).toHaveAttribute('preload', 'metadata')
  })
})
