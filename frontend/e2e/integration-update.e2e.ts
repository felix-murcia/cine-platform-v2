import { test, expect } from '@playwright/test'

test('Sprint 5c Update: New frontend shows admin sidebar and admin pages', async ({ page }) => {
  // Main page should show canonical brand in the page title.
  await page.goto('http://localhost:3001/')
  await expect(page).toHaveTitle(/Cine Platform V2/)
  await page.screenshot({ path: 'docs/evidence/sprint5c/home-updated.png', fullPage: true })
  
  // Admin manage page
  await page.goto('http://localhost:3001/admin/manage')
  await expect(page.locator('text=Panel Admin')).toBeVisible()
  await page.screenshot({ path: 'docs/evidence/sprint5c/admin-panel.png', fullPage: true })
  
  // Downloads admin
  await page.goto('http://localhost:3001/admin/downloads')
  await expect(page.locator('h2:has-text("Descargas")')).toBeVisible()
  await page.screenshot({ path: 'docs/evidence/sprint5c/downloads-updated.png', fullPage: true })
  
  // Optimize admin
  await page.goto('http://localhost:3001/admin/optimize')
  await expect(page.locator('h2:has-text("Optimizador")')).toBeVisible()
})
