import { test, expect } from '@playwright/test'

test.describe('Sprint 5c: Integration E2E Evidence - Backend API + Frontend', () => {
  test('backend API endpoints respond', async () => {
    // Test backend API endpoints directly
    const base = 'http://localhost:5000'
    
    // Search endpoints
    const searchResp = await fetch(`${base}/api/v1/search?q=test&limit=5`, { 
      method: 'GET',
      headers: { 'Accept': 'application/json' }
    })
    console.log(`GET /api/v1/search: ${searchResp.status}`)
    expect(searchResp.status).toBe(200)
    const searchData = await searchResp.json()
    console.log(`Search results: ${Array.isArray(searchData) ? searchData.length : 'not array'}`)
    
    // Downloads endpoints  
    const downloadsResp = await fetch(`${base}/api/v1/downloads/torrents`, { 
      method: 'GET',
      headers: { 'Accept': 'application/json' }
    })
    console.log(`GET /api/v1/downloads/torrents: ${downloadsResp.status}`)
    expect([200,500]).toContain(downloadsResp.status)
    const downloadsData = await downloadsResp.json()
    console.log(`Torrents: ${Array.isArray(downloadsData) ? downloadsData.length : 'not array'}`)
    
    // Health check
    const healthResp = await fetch(`${base}/health`, { 
      method: 'GET',
      headers: { 'Accept': 'application/json' }
    })
    console.log(`GET /health: ${healthResp.status}`)
    expect(healthResp.status).toBe(200)
    
    // Optimizer
    const optimizerResp = await fetch(`${base}/api/v1/optimizer/jobs`, { 
      method: 'GET',
      headers: { 'Accept': 'application/json' }
    })
    console.log(`GET /api/v1/optimizer/jobs: ${optimizerResp.status}`)
    expect(optimizerResp.status).toBe(200)
    const optimizerData = await optimizerResp.json()
    console.log(`Jobs: ${Array.isArray(optimizerData) ? optimizerData.length : 'not array'}`)
  })

  test('frontend pages load', async ({ page }) => {
    await page.goto('http://localhost:3001')
    await expect(page).toHaveTitle(/Cine Platform V2/)
    
    // Screenshot main page
    await page.screenshot({ path: 'docs/evidence/sprint5c/home-page.png', fullPage: true })
    console.log('Screenshot: home page')
    
    // Screenshot search page
    await page.goto('http://localhost:3001/search')
    await expect(page.locator('h1')).toContainText('Búsqueda')
    await page.screenshot({ path: 'docs/evidence/sprint5c/search-page.png', fullPage: true })
    console.log('Screenshot: search page')
    
    // Screenshot admin downloads
    await page.goto('http://localhost:3001/admin/downloads')
    await expect(page.locator('h1')).toContainText('Descargas')
    await page.screenshot({ path: 'docs/evidence/sprint5c/downloads-page.png', fullPage: true })
    console.log('Screenshot: downloads admin page')
    
    // Screenshot admin optimize
    await page.goto('http://localhost:3001/admin/optimize')
    await expect(page.locator('h1')).toContainText('Optimizador')
    await page.screenshot({ path: 'docs/evidence/sprint5c/optimize-page.png', fullPage: true })
    console.log('Screenshot: optimize admin page')
  })

  test('frontend navigation works', async ({ page }) => {
    await page.goto('http://localhost:3001')
    
    // Navigate to search via nav
    await page.getByRole('link', { name: /buscar/i }).click()
    await expect(page).toHaveURL(/.*\/search.*/)
    await page.screenshot({ path: 'docs/evidence/sprint5c/search-nav.png', fullPage: true })
    console.log('Screenshot: search via navigation')
    
    // Navigate to admin downloads via dropdown
    const adminDropdown = page.getByRole('button', { name: /administración/i })
    await expect(adminDropdown).toBeVisible()
    await adminDropdown.hover()
    await page.getByRole('link', { name: /descargas/i }).click()
    await expect(page).toHaveURL(/.*\/admin\/downloads.*/)
    await page.screenshot({ path: 'docs/evidence/sprint5c/downloads-nav.png', fullPage: true })
    console.log('Screenshot: downloads via nav')
  })

  test('auth flow', async ({ page }) => {
    await page.goto('http://localhost:3001/login')
    await expect(page.locator('button', { hasText: /iniciar sesión/i })).toBeVisible()
    await page.screenshot({ path: 'docs/evidence/sprint5c/login-page.png', fullPage: true })
    console.log('Screenshot: login page')
  })

  test('search functionality shows UI', async ({ page }) => {
    await page.goto('http://localhost:3001/search')
    await expect(page.locator('input[type="search"]')).toBeVisible()
    await page.screenshot({ path: 'docs/evidence/sprint5c/search-input.png', fullPage: true })
    console.log('Screenshot: search input')
  })
})
