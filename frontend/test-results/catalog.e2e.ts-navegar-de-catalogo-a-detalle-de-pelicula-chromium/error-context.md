# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: catalog.e2e.ts >> navegar de catalogo a detalle de pelicula
- Location: e2e/catalog.e2e.ts:12:1

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: locator('[data-testid="video-player"]')
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" locator('[data-testid="video-player"]') with timeout 5000ms
  - waiting for locator('[data-testid="video-player"]')

```

```yaml
- alert
- dialog "Server Error":
  - navigation:
    - button "previous" [disabled]:
      - img "previous"
    - button "next" [disabled]:
      - img "next"
    - text: 1 of 1 error Next.js (14.2.35) is outdated
    - link "(learn more)":
      - /url: https://nextjs.org/docs/messages/version-staleness
  - heading "Server Error" [level=1]
  - paragraph: "Error: Cannot find module './vendor-chunks/use-sync-external-store.js' Require stack: - /home/felix/Public/cine-platform-v2/frontend/.next/server/webpack-runtime.js - /home/felix/Public/cine-platform-v2/frontend/.next/server/app/movies/[id]/page.js - /home/felix/Public/cine-platform-v2/frontend/node_modules/next/dist/server/require.js - /home/felix/Public/cine-platform-v2/frontend/node_modules/next/dist/server/load-components.js - /home/felix/Public/cine-platform-v2/frontend/node_modules/next/dist/build/utils.js - /home/felix/Public/cine-platform-v2/frontend/node_modules/next/dist/server/dev/static-paths-worker.js - /home/felix/Public/cine-platform-v2/frontend/node_modules/next/dist/compiled/jest-worker/processChild.js"
  - text: This error happened while generating the page. Any console logs will be displayed in the terminal window.
  - heading "Call Stack" [level=2]
  - group:
    - img
    - img
    - text: Next.js
```

# Test source

```ts
  1  | import { test, expect } from '@playwright/test'
  2  | 
  3  | test('catalogo carga y muestra peliculas', async ({ page }) => {
  4  |   await page.goto('/catalog')
  5  |   await expect(page.locator('h1')).toContainText('Catálogo de Películas')
  6  |   // Espera a que cargue al menos una tarjeta de película o mensaje de vacío
  7  |   await expect(
  8  |     page.locator('.grid').or(page.locator('text=No hay películas disponibles'))
  9  |   ).toBeVisible({ timeout: 10000 })
  10 | })
  11 | 
  12 | test('navegar de catalogo a detalle de pelicula', async ({ page }) => {
  13 |   await page.goto('/catalog')
  14 |   // Si hay películas, hace clic en la primera
  15 |   const firstCard = page.locator('a[href^="/movies/"]').first()
  16 |   if ((await firstCard.count()) > 0) {
  17 |     await firstCard.click()
  18 |     await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })
> 19 |     await expect(page.locator('[data-testid="video-player"]')).toBeVisible()
     |                                                                ^ Error: expect(locator).toBeVisible() failed
  20 |     await expect(page.locator('video')).toHaveAttribute('preload', 'none')
  21 |   }
  22 | })
  23 | 
```