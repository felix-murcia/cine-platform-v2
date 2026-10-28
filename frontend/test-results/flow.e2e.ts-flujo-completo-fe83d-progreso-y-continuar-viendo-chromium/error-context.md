# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: flow.e2e.ts >> flujo completo OAuth2 → catálogo → detalle → reproducir → pausar → continuar viendo >> Firefox: flujo completo con registro de progreso y continuar viendo
- Location: e2e/flow.e2e.ts:75:3

# Error details

```
TimeoutError: page.waitForURL: Timeout 15000ms exceeded.
=========================== logs ===========================
waiting for navigation until "load"
============================================================
```

# Page snapshot

```yaml
- main [ref=e2]:
  - generic [ref=e4]:
    - heading "Cine Platform V2" [level=1] [ref=e5]
    - button "Iniciar sesión" [active] [ref=e7]
    - paragraph [ref=e8]: Al iniciar sesión, aceptas los términos de uso.
```

# Test source

```ts
  1   | import { test, expect } from '@playwright/test'
  2   | 
  3   | const OAUTH2_USER = 'cineuser'
  4   | const OAUTH2_PASS = 'CineTest123'
  5   | const MOVIE_ID = '550e8400-e29b-41d4-a716-446655440001'
  6   | 
  7   | /**
  8   |  * Flujo de login OAuth2 completo contra el servidor OAuth2 externo.
  9   |  * 1. Clic en "Iniciar sesión" en /login
  10  |  * 2. Backend retorna authorization_url -> redirige al servidor OAuth2
  11  |  * 3. Servidor OAuth2 pide login -> llenamos credenciales
  12  |  * 4. OAuth2 redirige al callback de Cine Platform
  13  |  * 5. Callback intercambia code por token, obtiene perfil, redirige a /
  14  |  */
  15  | async function doOAuth2Login(page: any) {
  16  |   // Paso 1: ir a la página de login
  17  |   await page.goto('/login')
  18  |   await expect(page.getByRole('button', { name: /iniciar sesión/i })).toBeVisible()
  19  | 
  20  |   // Paso 2: clic en "Iniciar sesión" -> redirige al servidor OAuth2
  21  |   await page.getByRole('button', { name: /iniciar sesión/i }).click()
  22  | 
  23  |   // Espera a que lleguemos al servidor OAuth2 (página de authorize/login)
> 24  |   await page.waitForURL(/.*localhost:8080.*/, { timeout: 15000 })
      |              ^ TimeoutError: page.waitForURL: Timeout 15000ms exceeded.
  25  | 
  26  |   // El servidor OAuth2 puede requerir login. Llenamos credenciales si hay formulario.
  27  |   const usernameInput = page.locator('input[name="username"], input[id="username"]')
  28  |   if ((await usernameInput.count()) > 0) {
  29  |     await usernameInput.fill(OAUTH2_USER)
  30  |     await page.locator('input[name="password"], input[id="password"]').fill(OAUTH2_PASS)
  31  |     await page.locator('button[type="submit"], input[type="submit"]').click()
  32  |   }
  33  | 
  34  |   // Después del login, el OAuth2 redirige al callback de Cine Platform
  35  |   await page.waitForURL(/.*localhost:3001\/auth\/callback.*/, { timeout: 15000 })
  36  | 
  37  |   // El callback procesa el code y redirige a /
  38  |   await page.waitForURL(/.*localhost:3001\/.*/, { timeout: 15000 })
  39  | 
  40  |   // Verificar que estamos autenticados (home cargado con navegación)
  41  |   await expect(page.locator('text=CINEV2')).toBeVisible({ timeout: 10000 })
  42  | }
  43  | 
  44  | test.describe('flujo completo OAuth2 → catálogo → detalle → reproducir → pausar → continuar viendo', () => {
  45  |   test('Chrome: flujo completo con registro de progreso y continuar viendo', async ({ page }) => {
  46  |     await doOAuth2Login(page)
  47  | 
  48  |     // Catálogo
  49  |     await page.getByRole('link', { name: /pel[ií]culas/i }).click()
  50  |     await expect(page.locator('h1')).toContainText(/cat[áa]logo/i, { timeout: 10000 })
  51  | 
  52  |     // Detalle de la primera película
  53  |     const firstCard = page.locator('a[href^="/movies/"]').first()
  54  |     await expect(firstCard).toBeVisible({ timeout: 10000 })
  55  |     const href = await firstCard.getAttribute('href')
  56  |     await firstCard.click()
  57  |     await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })
  58  | 
  59  |     // Reproductor con preload=none
  60  |     const video = page.locator('[data-testid="video-player"]')
  61  |     await expect(video).toHaveAttribute('preload', 'none')
  62  | 
  63  |     // Reproducir (clic en el video)
  64  |     await video.click()
  65  |     await page.waitForTimeout(2000)
  66  | 
  67  |     // Pausar (registra progreso)
  68  |     await video.click()
  69  |     await page.waitForTimeout(4000) // da tiempo al VideoPlayer de enviar progreso (3s debounce)
  70  | 
  71  |     // Cerrar navegador (contexto) - se hará al final del test por Playwright
  72  |     // Volver a entrar: nuevo contexto con login de nuevo
  73  |   })
  74  | 
  75  |   test('Firefox: flujo completo con registro de progreso y continuar viendo', async ({ page }) => {
  76  |     await doOAuth2Login(page)
  77  | 
  78  |     // Ir directamente al detalle de la película (UUID válido)
  79  |     await page.goto(`/movies/${MOVIE_ID}`)
  80  |     await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })
  81  | 
  82  |     // Reproductor con preload=none
  83  |     const video = page.locator('[data-testid="video-player"]')
  84  |     await expect(video).toHaveAttribute('preload', 'none')
  85  | 
  86  |     // Reproducir y pausar
  87  |     await video.click()
  88  |     await page.waitForTimeout(2000)
  89  |     await video.click()
  90  |     await page.waitForTimeout(4000)
  91  | 
  92  |     // Verificar progreso registrado en el backend (continuar viendo)
  93  |     // Navegar a continuar viendo (requiere estar autenticado)
  94  |     await page.getByRole('link', { name: /continuar viendo/i }).click()
  95  |     await expect(page.locator('text=Continuar viendo')).toBeVisible({ timeout: 10000 })
  96  |   })
  97  | 
  98  |   test('Móvil: flujo completo con registro de progreso y continuar viendo', async ({ page }) => {
  99  |     await doOAuth2Login(page)
  100 | 
  101 |     // Ir al detalle de la película
  102 |     await page.goto(`/movies/${MOVIE_ID}`)
  103 |     await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })
  104 | 
  105 |     // Reproductor con preload=none
  106 |     const video = page.locator('[data-testid="video-player"]')
  107 |     await expect(video).toHaveAttribute('preload', 'none')
  108 | 
  109 |     // Reproducir y pausar
  110 |     await video.click()
  111 |     await page.waitForTimeout(2000)
  112 |     await video.click()
  113 |     await page.waitForTimeout(4000)
  114 | 
  115 |     // Verificar continuar viendo
  116 |     await page.getByRole('link', { name: /continuar viendo/i }).click()
  117 |     await expect(page.locator('text=Continuar viendo')).toBeVisible({ timeout: 10000 })
  118 |   })
  119 | })
  120 | 
```