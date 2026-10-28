# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: catalog.e2e.ts >> catalogo carga y muestra peliculas
- Location: e2e/catalog.e2e.ts:3:1

# Error details

```
Error: expect(locator).toContainText(expected) failed

Locator: locator('h1')
Expected substring: "Catálogo de Películas"
Timeout: 5000ms
Error: element(s) not found

Call log:
  - Expect "toContainText" locator('h1') with timeout 5000ms
  - waiting for locator('h1')
    2 × locator resolved to <h1 id="nextjs__container_errors_label">Server Error</h1>
      - unexpected value "Server Error"

```

```yaml
- heading "Películas" [level=2]
- link "Inception Ciencia Ficción • 2010":
  - /url: /movies/m1
  - heading "Inception" [level=3]
  - text: Ciencia Ficción • 2010
- link "The Matrix Ciencia Ficción • 1999":
  - /url: /movies/m2
  - heading "The Matrix" [level=3]
  - text: Ciencia Ficción • 1999
- link "Dune Sci-Fi • 2021":
  - /url: /movies/m3
  - heading "Dune" [level=3]
  - text: Sci-Fi • 2021
```

# Test source

```ts
  1  | import { test, expect } from '@playwright/test'
  2  | 
  3  | test('catalogo carga y muestra peliculas', async ({ page }) => {
  4  |   await page.goto('/catalog')
> 5  |   await expect(page.locator('h1')).toContainText('Catálogo de Películas')
     |                                    ^ Error: expect(locator).toContainText(expected) failed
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
  19 |     await expect(page.locator('[data-testid="video-player"]')).toBeVisible()
  20 |     await expect(page.locator('video')).toHaveAttribute('preload', 'none')
  21 |   }
  22 | })
  23 | 
```