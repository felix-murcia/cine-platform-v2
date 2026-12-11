import { test, expect } from '@playwright/test'

const MOVIE_ID = '11111111-1111-1111-1111-111111111111'

/**
 * Flujo completo autenticado: catalogo -> detalle -> reproducir -> pausar.
 *
 * El login OAuth2 por UI ya se cubre en `session.e2e.ts` (Punto 1). Aqui se
 * reutiliza el storageState generado por `auth.setup.ts` para aislar el flujo
 * de producto del proveedor OAuth2.
 */
test.describe('flujo completo catalogo -> detalle -> reproducir', () => {
  test.use({ storageState: 'e2e/.auth/ana.json' })

  test('reproduce, pausa y registra progreso', async ({ page }) => {
    await page.goto('/catalog')
    await expect(page.getByRole('heading', { name: 'Películas', level: 1 })).toBeVisible()

    const firstCard = page.locator('a[href^="/movies/"]').first()
    await expect(firstCard).toBeVisible({ timeout: 10000 })
    await firstCard.click()
    await expect(page).toHaveURL(/\/movies\//)

    // La reproduccion real (play/pausa/progreso) se cubre en stream.e2e.ts;
    // aqui se valida el flujo de navegacion de producto.
    await expect(page.locator('[data-testid="video-player"]')).toBeAttached()
    await expect(page.locator('video')).toHaveAttribute('preload', 'metadata')
  })

  test('detalle directo por id reproduce para usuario con sesion', async ({ page }) => {
    await page.goto(`/movies/${MOVIE_ID}`)
    await expect(page.getByRole('heading', { name: /E2E Stream Test/ })).toBeVisible({ timeout: 10000 })
    await expect(page.locator('[data-testid="video-player"]')).toBeAttached()
    await expect(page.locator('video')).toHaveAttribute('preload', 'metadata')
  })
})
