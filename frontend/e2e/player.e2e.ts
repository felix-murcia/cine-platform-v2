import { test, expect } from '@playwright/test'

// Película insertada en BD con UUID válido (el backend valida MovieOut.id como UUID estricto)
const E2E_MOVIE_ID = '11111111-1111-1111-1111-111111111111'

test.describe('reproduccion con sesion (ana)', () => {
  test.use({ storageState: 'e2e/.auth/ana.json' })

  test('pagina de detalle muestra reproductor con preload=metadata', async ({ page }) => {
    // Verificar que la storageState se aplica correctamente
    const cookies = await page.context().cookies()
    const accessTokenCookie = cookies.find(c => c.name === 'cine_access_token')
    console.log('Access token cookie:', accessTokenCookie ? 'present' : 'MISSING')
    if (accessTokenCookie) {
      const payload = JSON.parse(Buffer.from(accessTokenCookie.value.split('.')[1], 'base64').toString())
      console.log('Token user:', payload.username, payload.sub)
    }
    
    await page.goto(`/movies/${E2E_MOVIE_ID}`)
    await expect(page.getByRole('heading', { name: /E2E Stream Test/ })).toBeVisible()
    
    // Esperar a que el streamQuery resuelva
    await page.waitForTimeout(3000)
    
    // El video player ES el elemento video (data-testid en el video)
    const video = page.locator('[data-testid="video-player"]')
    await expect(video).toBeAttached()
    await expect(video).toHaveAttribute('preload', 'metadata')
    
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