# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: auth.e2e.ts >> desde el home se puede ir a la pagina de login
- Location: e2e/auth.e2e.ts:17:1

# Error details

```
Test timeout of 30000ms exceeded.
```

```
Error: locator.click: Test timeout of 30000ms exceeded.
Call log:
  - waiting for getByRole('link', { name: /iniciar sesi[oó]n/i }).first()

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
      - heading "Catálogo — Películas" [level=2] [ref=e17]
      - paragraph [ref=e18]: Ver catálogo completo con búsqueda por título, género y año.
    - link [ref=e19] [cursor=pointer]:
      - /url: /series
      - heading "Catálogo — Series" [level=2] [ref=e23]
      - paragraph [ref=e24]: Explora series por temporada, episodio y género.
  - generic [ref=e25]:
    - link [ref=e26] [cursor=pointer]:
      - /url: /admin
      - heading "Admin" [level=3] [ref=e33]
      - paragraph [ref=e34]: Panel de administración
    - link [ref=e35] [cursor=pointer]:
      - /url: /admin/sync
      - heading "Sincronizar" [level=3] [ref=e40]
      - paragraph [ref=e41]: Sincronizar catálogo
    - link [ref=e42] [cursor=pointer]:
      - /url: /admin/downloads
      - heading "Descargas" [level=3] [ref=e47]
      - paragraph [ref=e48]: Gestionar torrents
    - link [ref=e49] [cursor=pointer]:
      - /url: /admin/optimize
      - heading "Optimizador" [level=3] [ref=e56]
      - paragraph [ref=e57]: Optimizar videos
```

# Test source

```ts
  1  | import { test, expect } from '@playwright/test'
  2  | 
  3  | test('pagina de login carga y muestra boton de inicio de sesion', async ({ page }) => {
  4  |   await page.goto('/login')
  5  |   await expect(
  6  |     page.getByRole('button', { name: /iniciar sesi[oó]n/i })
  7  |   ).toBeVisible()
  8  | })
  9  | 
  10 | test('pagina de login no hace referencia a Google', async ({ page }) => {
  11 |   await page.goto('/login')
  12 |   await expect(
  13 |     page.getByText(/google/i)
  14 |   ).not.toBeVisible()
  15 | })
  16 | 
  17 | test('desde el home se puede ir a la pagina de login', async ({ page }) => {
  18 |   await page.goto('/')
> 19 |   await page.getByRole('link', { name: /iniciar sesi[oó]n/i }).first().click()
     |                                                                        ^ Error: locator.click: Test timeout of 30000ms exceeded.
  20 |   await expect(page).toHaveURL(/.*\/login/)
  21 | })
  22 | 
```