import { test, expect } from '@playwright/test'

test('Sprint 5c Update: New frontend shows admin sidebar and admin pages', async ({ page }) => {
  await page.goto('http://localhost:3001/')
  await expect(page).toHaveTitle(/Cine Platform V2/)
  await page.screenshot({ path: 'docs/evidence/sprint5c/home-updated.png', fullPage: true })
})

test.describe('admin', () => {
  test.use({ storageState: 'e2e/.auth/admin.json' })

  test('admin panel pages render', async ({ page }) => {
    await page.goto('http://localhost:3001/admin/manage')
    await expect(
      page.getByRole('heading', { name: /Panel de Administración/i })
    ).toBeVisible()
    await page.screenshot({ path: 'docs/evidence/sprint5c/admin-panel.png', fullPage: true })

    await page.goto('http://localhost:3001/admin/downloads')
    await expect(page.getByRole('heading', { name: 'Descargas Activas' })).toBeVisible()
    await page.screenshot({ path: 'docs/evidence/sprint5c/downloads-updated.png', fullPage: true })

    await page.goto('http://localhost:3001/admin/optimize')
    await expect(
      page.getByRole('heading', { name: /Optimizador de Vídeo/i })
    ).toBeVisible()
  })
})
