import { test, expect } from '@playwright/test'

const pages = [
  { path: '/', name: 'home' },
  { path: '/catalog', name: 'catalog' },
  { path: '/series', name: 'series' },
  { path: '/search', name: 'search' },
  { path: '/admin/manage', name: 'admin-panel' },
  { path: '/admin/sync', name: 'admin-sync' },
  { path: '/admin/optimize', name: 'admin-optimize' },
  { path: '/admin/downloads', name: 'admin-downloads' },
]

for (const p of pages) {
  test(`frontend ${p.path}`, async ({ page }) => {
    await page.goto(`http://100.91.167.17:3001${p.path}`)
    await expect(page.locator('body')).toBeVisible()
    await page.screenshot({ path: `docs/evidence/sprint5c/${p.name}-fresh.png`, fullPage: true })
  })
}
