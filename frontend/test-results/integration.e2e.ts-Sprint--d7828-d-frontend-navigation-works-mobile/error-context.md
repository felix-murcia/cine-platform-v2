# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: integration.e2e.ts >> Sprint 5c: Integration E2E Evidence - Backend API + Frontend >> frontend navigation works
- Location: e2e/integration.e2e.ts:74:3

# Error details

```
Test timeout of 30000ms exceeded.
```

```
Error: locator.click: Test timeout of 30000ms exceeded.
Call log:
  - waiting for getByRole('link', { name: /buscar/i })

```

# Page snapshot

```yaml
- generic [ref=e2]:
  - generic [ref=e3]:
    - heading "CINE V2" [level=1] [ref=e4]
    - paragraph [ref=e5]: "Plataforma de catálogo multimedia. Admin: Panel central."
  - generic [ref=e6]:
    - link [ref=e7] [cursor=pointer]:
      - /url: /catalog
      - heading "Catálogo — Películas" [level=2] [ref=e10]
      - paragraph [ref=e11]: Ver catálogo completo con búsqueda por título, género y año.
    - link [ref=e12] [cursor=pointer]:
      - /url: /series
      - heading "Catálogo — Series" [level=2] [ref=e16]
      - paragraph [ref=e17]: Explora series por temporada, episodio y género.
  - generic [ref=e18]:
    - link [ref=e19] [cursor=pointer]:
      - /url: /admin
      - heading "Admin" [level=3] [ref=e22]
      - paragraph [ref=e23]: Panel de administración
    - link [ref=e24] [cursor=pointer]:
      - /url: /admin/sync
      - heading "Sincronizar" [level=3] [ref=e28]
      - paragraph [ref=e29]: Sincronizar catálogo
    - link [ref=e30] [cursor=pointer]:
      - /url: /admin/downloads
      - heading "Descargas" [level=3] [ref=e34]
      - paragraph [ref=e35]: Gestionar torrents
    - link [ref=e36] [cursor=pointer]:
      - /url: /admin/optimize
      - heading "Optimizador" [level=3] [ref=e39]
      - paragraph [ref=e40]: Optimizar videos
```

# Test source

```ts
  1   | import { test, expect } from '@playwright/test'
  2   | 
  3   | test.describe('Sprint 5c: Integration E2E Evidence - Backend API + Frontend', () => {
  4   |   test('backend API endpoints respond', async () => {
  5   |     // Test backend API endpoints directly
  6   |     const base = 'http://localhost:5000'
  7   |     
  8   |     // Search endpoints
  9   |     const searchResp = await fetch(`${base}/api/v1/search?q=test&limit=5`, { 
  10  |       method: 'GET',
  11  |       headers: { 'Accept': 'application/json' }
  12  |     })
  13  |     console.log(`GET /api/v1/search: ${searchResp.status}`)
  14  |     expect(searchResp.status).toBe(200)
  15  |     const searchData = await searchResp.json()
  16  |     console.log(`Search results: ${Array.isArray(searchData) ? searchData.length : 'not array'}`)
  17  |     
  18  |     // Downloads endpoints  
  19  |     const downloadsResp = await fetch(`${base}/api/v1/downloads/torrents`, { 
  20  |       method: 'GET',
  21  |       headers: { 'Accept': 'application/json' }
  22  |     })
  23  |     console.log(`GET /api/v1/downloads/torrents: ${downloadsResp.status}`)
  24  |     expect([200,500]).toContain(downloadsResp.status)
  25  |     const downloadsData = await downloadsResp.json()
  26  |     console.log(`Torrents: ${Array.isArray(downloadsData) ? downloadsData.length : 'not array'}`)
  27  |     
  28  |     // Health check
  29  |     const healthResp = await fetch(`${base}/health`, { 
  30  |       method: 'GET',
  31  |       headers: { 'Accept': 'application/json' }
  32  |     })
  33  |     console.log(`GET /health: ${healthResp.status}`)
  34  |     expect(healthResp.status).toBe(200)
  35  |     
  36  |     // Optimizer
  37  |     const optimizerResp = await fetch(`${base}/api/v1/optimizer/jobs`, { 
  38  |       method: 'GET',
  39  |       headers: { 'Accept': 'application/json' }
  40  |     })
  41  |     console.log(`GET /api/v1/optimizer/jobs: ${optimizerResp.status}`)
  42  |     expect(optimizerResp.status).toBe(200)
  43  |     const optimizerData = await optimizerResp.json()
  44  |     console.log(`Jobs: ${Array.isArray(optimizerData) ? optimizerData.length : 'not array'}`)
  45  |   })
  46  | 
  47  |   test('frontend pages load', async ({ page }) => {
  48  |     await page.goto('http://localhost:3001')
  49  |     await expect(page).toHaveTitle(/Cine Platform V2/)
  50  |     
  51  |     // Screenshot main page
  52  |     await page.screenshot({ path: 'docs/evidence/sprint5c/home-page.png', fullPage: true })
  53  |     console.log('Screenshot: home page')
  54  |     
  55  |     // Screenshot search page
  56  |     await page.goto('http://localhost:3001/search')
  57  |     await expect(page.locator('h1')).toContainText('Búsqueda')
  58  |     await page.screenshot({ path: 'docs/evidence/sprint5c/search-page.png', fullPage: true })
  59  |     console.log('Screenshot: search page')
  60  |     
  61  |     // Screenshot admin downloads
  62  |     await page.goto('http://localhost:3001/admin/downloads')
  63  |     await expect(page.locator('h1')).toContainText('Descargas')
  64  |     await page.screenshot({ path: 'docs/evidence/sprint5c/downloads-page.png', fullPage: true })
  65  |     console.log('Screenshot: downloads admin page')
  66  |     
  67  |     // Screenshot admin optimize
  68  |     await page.goto('http://localhost:3001/admin/optimize')
  69  |     await expect(page.locator('h1')).toContainText('Optimizador')
  70  |     await page.screenshot({ path: 'docs/evidence/sprint5c/optimize-page.png', fullPage: true })
  71  |     console.log('Screenshot: optimize admin page')
  72  |   })
  73  | 
  74  |   test('frontend navigation works', async ({ page }) => {
  75  |     await page.goto('http://localhost:3001')
  76  |     
  77  |     // Navigate to search via nav
> 78  |     await page.getByRole('link', { name: /buscar/i }).click()
      |                                                       ^ Error: locator.click: Test timeout of 30000ms exceeded.
  79  |     await expect(page).toHaveURL(/.*\/search.*/)
  80  |     await page.screenshot({ path: 'docs/evidence/sprint5c/search-nav.png', fullPage: true })
  81  |     console.log('Screenshot: search via navigation')
  82  |     
  83  |     // Navigate to admin downloads via dropdown
  84  |     const adminDropdown = page.getByRole('button', { name: /administración/i })
  85  |     await expect(adminDropdown).toBeVisible()
  86  |     await adminDropdown.hover()
  87  |     await page.getByRole('link', { name: /descargas/i }).click()
  88  |     await expect(page).toHaveURL(/.*\/admin\/downloads.*/)
  89  |     await page.screenshot({ path: 'docs/evidence/sprint5c/downloads-nav.png', fullPage: true })
  90  |     console.log('Screenshot: downloads via nav')
  91  |   })
  92  | 
  93  |   test('auth flow', async ({ page }) => {
  94  |     await page.goto('http://localhost:3001/login')
  95  |     await expect(page.locator('button', { hasText: /iniciar sesión/i })).toBeVisible()
  96  |     await page.screenshot({ path: 'docs/evidence/sprint5c/login-page.png', fullPage: true })
  97  |     console.log('Screenshot: login page')
  98  |   })
  99  | 
  100 |   test('search functionality shows UI', async ({ page }) => {
  101 |     await page.goto('http://localhost:3001/search')
  102 |     await expect(page.locator('input[type="search"]')).toBeVisible()
  103 |     await page.screenshot({ path: 'docs/evidence/sprint5c/search-input.png', fullPage: true })
  104 |     console.log('Screenshot: search input')
  105 |   })
  106 | })
  107 | 
```