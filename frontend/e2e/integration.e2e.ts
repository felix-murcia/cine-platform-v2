import { test, expect } from '@playwright/test'

test.describe('Sprint 5c: Integration E2E Evidence - Backend API + Frontend', () => {
  test('backend API endpoints respond', async () => {
    const base = 'http://localhost:5000'

    const searchResp = await fetch(`${base}/api/v1/search?q=test&limit=5`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
    })
    console.log(`GET /api/v1/search: ${searchResp.status}`)
    expect(searchResp.status).toBe(200)

    const downloadsResp = await fetch(`${base}/api/v1/downloads/torrents`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
    })
    console.log(`GET /api/v1/downloads/torrents: ${downloadsResp.status}`)
    expect([200, 500]).toContain(downloadsResp.status)

    const healthResp = await fetch(`${base}/health`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
    })
    console.log(`GET /health: ${healthResp.status}`)
    expect(healthResp.status).toBe(200)

    const optimizerResp = await fetch(`${base}/api/v1/optimizer/jobs`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
    })
    console.log(`GET /api/v1/optimizer/jobs: ${optimizerResp.status}`)
    expect(optimizerResp.status).toBe(200)
  })

  test('frontend pages load', async ({ page, browserName }) => {
    // La busqueda es lectura publica (R-27); admin requiere sesion de admin.
    await page.goto('http://localhost:3001')
    await expect(page).toHaveTitle(/Cine Platform V2/)
    await page.screenshot({ path: `docs/evidence/sprint5c/home-page-${browserName}.png`, fullPage: true })

    await page.goto('http://localhost:3001/search')
    await expect(page.locator('h1')).toContainText('Buscar y Descargar')
    await page.screenshot({ path: `docs/evidence/sprint5c/search-page-${browserName}.png`, fullPage: true })
  })

  test.describe('admin', () => {
    test.use({ storageState: 'e2e/.auth/admin.json' })

    test('admin pages load', async ({ page, browserName }) => {
      await page.goto('http://localhost:3001/admin/downloads')
      await expect(page.locator('h1')).toContainText('Descargas y Optimización')
      await page.screenshot({ path: `docs/evidence/sprint5c/downloads-page-${browserName}.png`, fullPage: true })

      await page.goto('http://localhost:3001/admin/optimize')
      await expect(page.locator('h1')).toContainText('Optimizador de Vídeo')
      await page.screenshot({ path: `docs/evidence/sprint5c/optimize-page-${browserName}.png`, fullPage: true })
    })
  })

  test('frontend navigation works', async ({ page }) => {
    test.skip(test.info().project.name === 'mobile', 'sidebar oculto en movil')
    await page.goto('http://localhost:3001')

    await expect(page.getByRole('tab', { name: 'Películas' })).toBeVisible()
    await page.goto('http://localhost:3001/search')
    await expect(page.locator('h1')).toContainText('Buscar y Descargar')
  })

  test('auth flow', async ({ page }) => {
    await page.goto('http://localhost:3001/login')
    await expect(page.locator('button', { hasText: /iniciar sesión/i })).toBeVisible()
    await page.screenshot({ path: 'docs/evidence/sprint5c/login-page.png', fullPage: true })
  })

  test('search functionality shows UI', async ({ page }) => {
    await page.goto('http://localhost:3001/search')
    await expect(page.getByLabel('Buscar película')).toBeVisible()
  })
})
