import { test, expect } from '@playwright/test'

// Película insertada en BD con UUID válido (el backend valida MovieOut.id como UUID estricto)
const E2E_MOVIE_ID = '11111111-1111-1111-1111-111111111111'

test('pagina de detalle sin sesion muestra info pero pide login para reproducir', async ({ page }) => {
  await page.goto(`/movies/${E2E_MOVIE_ID}`)
  await expect(page.locator('h1')).toContainText('E2E Stream Test')
  // Sin sesion: el detalle es visible, pero el reproductor no
  await expect(page.locator('text=Inicia sesión para reproducir este contenido.')).toBeVisible()
  await expect(page.locator('[data-testid="video-player"]')).toHaveCount(0)
})

test('pagina de continuar viendo sin sesion pide login', async ({ page }) => {
  await page.goto('/continue-watching')
  await expect(page.locator('text=Inicia sesión para ver tu progreso')).toBeVisible()
})

test.describe('reproduccion con sesion (ana)', () => {
  test.use({ storageState: 'e2e/.auth/ana.json' })

  test('pagina de detalle muestra reproductor con preload=none', async ({ page }) => {
    // Verificar que la storageState se aplica correctamente
    const cookies = await page.context().cookies()
    const accessTokenCookie = cookies.find(c => c.name === 'cine_access_token')
    console.log('Access token cookie:', accessTokenCookie ? 'present' : 'MISSING')
    if (accessTokenCookie) {
      const payload = JSON.parse(Buffer.from(accessTokenCookie.value.split('.')[1], 'base64').toString())
      console.log('Token user:', payload.username, payload.sub)
    }
    
    await page.goto(`/movies/${E2E_MOVIE_ID}`)
    await expect(page.locator('h1')).toContainText('E2E Stream Test')
    
    // Esperar a que el streamQuery resuelva
    await page.waitForTimeout(3000)
    
    // El video player ES el elemento video (data-testid en el video)
    const video = page.locator('[data-testid="video-player"]')
    await expect(video).toBeVisible()
    await expect(video).toHaveAttribute('preload', 'none')
    
    // Verificar el src del source
    const source = video.locator('source')
    const sourceCount = await source.count()
    console.log('Source count:', sourceCount)
    if (sourceCount > 0) {
      const src = await source.getAttribute('src')
      console.log('Stream src:', src)
      expect(src).toContain(`/stream/movie/${E2E_MOVIE_ID}?token=`)
    } else {
      console.log('No source element found')
    }
  })
})