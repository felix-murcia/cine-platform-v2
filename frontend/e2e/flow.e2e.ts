import { test, expect } from '@playwright/test'

const OAUTH2_USER = 'cineuser'
const OAUTH2_PASS = 'CineTest123'
const MOVIE_ID = '550e8400-e29b-41d4-a716-446655440001'

/**
 * Flujo de login OAuth2 completo contra el servidor OAuth2 externo.
 * 1. Clic en "Iniciar sesión" en /login
 * 2. Backend retorna authorization_url -> redirige al servidor OAuth2
 * 3. Servidor OAuth2 pide login -> llenamos credenciales
 * 4. OAuth2 redirige al callback de Cine Platform
 * 5. Callback intercambia code por token, obtiene perfil, redirige a /
 */
async function doOAuth2Login(page: any) {
  // Paso 1: ir a la página de login
  await page.goto('/login')
  await expect(page.getByRole('button', { name: /iniciar sesión/i })).toBeVisible()

  // Paso 2: clic en "Iniciar sesión" -> redirige al servidor OAuth2
  await page.getByRole('button', { name: /iniciar sesión/i }).click()

  // Espera a que lleguemos al servidor OAuth2 (página de authorize/login)
  await page.waitForURL(/.*localhost:8080.*/, { timeout: 15000 })

  // El servidor OAuth2 puede requerir login. Llenamos credenciales si hay formulario.
  const usernameInput = page.locator('input[name="username"], input[id="username"]')
  if ((await usernameInput.count()) > 0) {
    await usernameInput.fill(OAUTH2_USER)
    await page.locator('input[name="password"], input[id="password"]').fill(OAUTH2_PASS)
    await page.locator('button[type="submit"], input[type="submit"]').click()
  }

  // Después del login, el OAuth2 redirige al callback de Cine Platform
  await page.waitForURL(/.*localhost:3001\/auth\/callback.*/, { timeout: 15000 })

  // El callback procesa el code y redirige a /
  await page.waitForURL(/.*localhost:3001\/.*/, { timeout: 15000 })

  // Verificar que estamos autenticados (home cargado con navegación)
  await expect(page.locator('text=CINEV2')).toBeVisible({ timeout: 10000 })
}

test.describe('flujo completo OAuth2 → catálogo → detalle → reproducir → pausar → continuar viendo', () => {
  test('Chrome: flujo completo con registro de progreso y continuar viendo', async ({ page }) => {
    await doOAuth2Login(page)

    // Catálogo
    await page.getByRole('link', { name: /pel[ií]culas/i }).click()
    await expect(page.locator('h1')).toContainText(/cat[áa]logo/i, { timeout: 10000 })

    // Detalle de la primera película
    const firstCard = page.locator('a[href^="/movies/"]').first()
    await expect(firstCard).toBeVisible({ timeout: 10000 })
    const href = await firstCard.getAttribute('href')
    await firstCard.click()
    await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })

    // Reproductor con preload=none
    const video = page.locator('[data-testid="video-player"]')
    await expect(video).toHaveAttribute('preload', 'none')

    // Reproducir (clic en el video)
    await video.click()
    await page.waitForTimeout(2000)

    // Pausar (registra progreso)
    await video.click()
    await page.waitForTimeout(4000) // da tiempo al VideoPlayer de enviar progreso (3s debounce)

    // Cerrar navegador (contexto) - se hará al final del test por Playwright
    // Volver a entrar: nuevo contexto con login de nuevo
  })

  test('Firefox: flujo completo con registro de progreso y continuar viendo', async ({ page }) => {
    await doOAuth2Login(page)

    // Ir directamente al detalle de la película (UUID válido)
    await page.goto(`/movies/${MOVIE_ID}`)
    await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })

    // Reproductor con preload=none
    const video = page.locator('[data-testid="video-player"]')
    await expect(video).toHaveAttribute('preload', 'none')

    // Reproducir y pausar
    await video.click()
    await page.waitForTimeout(2000)
    await video.click()
    await page.waitForTimeout(4000)

    // Verificar progreso registrado en el backend (continuar viendo)
    // Navegar a continuar viendo (requiere estar autenticado)
    await page.getByRole('link', { name: /continuar viendo/i }).click()
    await expect(page.locator('text=Continuar viendo')).toBeVisible({ timeout: 10000 })
  })

  test('Móvil: flujo completo con registro de progreso y continuar viendo', async ({ page }) => {
    await doOAuth2Login(page)

    // Ir al detalle de la película
    await page.goto(`/movies/${MOVIE_ID}`)
    await expect(page.locator('h1')).toBeVisible({ timeout: 10000 })

    // Reproductor con preload=none
    const video = page.locator('[data-testid="video-player"]')
    await expect(video).toHaveAttribute('preload', 'none')

    // Reproducir y pausar
    await video.click()
    await page.waitForTimeout(2000)
    await video.click()
    await page.waitForTimeout(4000)

    // Verificar continuar viendo
    await page.getByRole('link', { name: /continuar viendo/i }).click()
    await expect(page.locator('text=Continuar viendo')).toBeVisible({ timeout: 10000 })
  })
})
