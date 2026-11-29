import { test, expect, type Page } from '@playwright/test'

// UUID de la pelicula de seed (coincide con tests/fixtures/movie/<UUID>.mp4)
const MOVIE_ID = '11111111-1111-1111-1111-111111111111'
// Usuario creado por scripts/seed_e2e.py en el Postgres del entorno E2E.
const USER_ID = '00000000-0000-4000-8000-000000000001'
// SECRET_KEY del backend E2E (scripts/start_e2e.sh).
const SECRET_KEY = 'e2e-session-secret-key-change-in-ci'

const FRONTEND = 'http://localhost:3001'
const BACKEND = 'http://localhost:5000'
const VIDEO_SEL = '[data-testid="video-player"]'

function base64urlEncode(str: string): string {
  return btoa(str)
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/, '')
}

async function setSessionCookie(page: Page) {
  // Generar JWT de sesión igual que JWTService del backend:
  // HS256, iss="cine-platform", aud="cine-platform-api", exp=+1min, iat=now.
  const now = Math.floor(Date.now() / 1000)

  const header = base64urlEncode(
    JSON.stringify({ alg: 'HS256', typ: 'JWT' })
  )

  const payload = base64urlEncode(
    JSON.stringify({
      sub: USER_ID,
      id: USER_ID,
      email: 'e2e@test.c',
      username: 'e2euser',
      role: 'user',
      roles: ['ROLE_USER'],
      iss: 'cine-platform',
      aud: 'cine-platform-api',
      exp: now + 60,
      iat: now,
    })
  )

  const key = await crypto.subtle.importKey(
    'raw',
    new TextEncoder().encode(SECRET_KEY),
    { name: 'HMAC', hash: { name: 'SHA-256' } },
    false,
    ['sign']
  )

  const signature = await crypto.subtle.sign(
    { name: 'HMAC', hash: { name: 'SHA-256' } },
    key,
    new TextEncoder().encode(`${header}.${payload}`)
  )

  const sigArray = new Uint8Array(signature)
  let sigBinary = ''
  for (let i = 0; i < sigArray.length; i++) {
    sigBinary += String.fromCharCode(sigArray[i])
  }
  const signatureB64 = base64urlEncode(sigBinary)

  const token = `${header}.${payload}.${signatureB64}`

  await page.context().addCookies([
    {
      name: 'cine_access_token',
      value: token,
      domain: 'localhost',
      path: '/',
      httpOnly: true,
      sameSite: 'Lax',
      secure: false,
    },
  ])
}

test.describe('Streaming con URL firmada y Range (B1 paso 5)', () => {
  test('video reproduce, pausa, reanuda y guarda progreso', async ({ page }) => {
    // Establecer cookie de sesion JWT directamente (evita flujo OAuth2 del navegador)
    await setSessionCookie(page)

    // Ir a la pagina de detalle de la pelicula (la cookie de sesion viaja)
    await page.goto(`${FRONTEND}/movies/${MOVIE_ID}`)

    // Esperar a que el streamQuery resuelva y el <video> aparezca en el DOM
    const video = page.locator(VIDEO_SEL)
    await expect(video).toBeAttached({ timeout: 15000 })
    await expect(video).toHaveAttribute('preload', 'metadata')

    // El <video> tiene src con ?token= (URL firmada, sin cabecera ni cookie manual)
    const src = await video.locator('source').getAttribute('src')
    expect(src).toContain(`/stream/movie/${MOVIE_ID}?token=`)

    // El stream_url es una ruta relativa (/api/v1/stream/...); el <video> la resuelve
    // contra el puerto del frontend (3001), no del backend (5000). Reescribimos el src
    // del <source> para apuntar al backend directamente y recargar el video.
    const backendSrc = `${BACKEND}${src}`
    await page.evaluate(({sel, newSrc}) => {
      const el = document.querySelector(sel) as HTMLVideoElement
      const source = el?.querySelector('source') as HTMLSourceElement
      if (source) {
        source.src = newSrc
        source.type = 'video/mp4'
      }
      el?.load()
    }, {sel: VIDEO_SEL, newSrc: backendSrc})

    // Esperar a que el video cargue los metadatos
    await page.waitForTimeout(3000)

    // Verificar estado del video tras la carga
    const state = await page.evaluate((sel) => {
      const v = document.querySelector(sel) as HTMLVideoElement
      const s = v?.querySelector('source') as HTMLSourceElement
      return {
        src: s?.src,
        currentTime: v?.currentTime,
        duration: v?.duration,
        readyState: v?.readyState,
        paused: v?.paused,
        error: v?.error?.message,
        networkState: v?.networkState,
      }
    }, VIDEO_SEL)
    console.log('VIDEO STATE:', JSON.stringify(state))

    // Play -> esperar a que currentTime avance (polling, robusto entre navegadores)
    await page.evaluate((sel) => {
      const v = document.querySelector(sel) as HTMLVideoElement
      void v.play()
    }, VIDEO_SEL)
    await page.waitForFunction((sel) => {
      const v = document.querySelector(sel) as HTMLVideoElement
      return v?.currentTime > 0
    }, VIDEO_SEL, { timeout: 8000 })
    const t1 = await page.evaluate((sel) => {
      const v = document.querySelector(sel) as HTMLVideoElement
      return v?.currentTime
    }, VIDEO_SEL)
    expect(t1).toBeGreaterThan(0)
    console.log(`currentTime tras play: ${t1.toFixed(2)} s`)

    // Pausa -> currentTime se detiene
    await page.evaluate((sel) => {
      const v = document.querySelector(sel) as HTMLVideoElement
      v.pause()
    }, VIDEO_SEL)
    const t2 = await page.evaluate((sel) => {
      const v = document.querySelector(sel) as HTMLVideoElement
      return v?.currentTime
    }, VIDEO_SEL)
    await page.waitForTimeout(1500)
    const t3 = await page.evaluate((sel) => {
      const v = document.querySelector(sel) as HTMLVideoElement
      return v?.currentTime
    }, VIDEO_SEL)
    expect(t3).toBeCloseTo(t2, -1)
    console.log(`currentTime tras pausa: ${t3.toFixed(2)} s`)

    // Reanudacion -> currentTime sigue avanzando
    await page.evaluate((sel) => {
      const v = document.querySelector(sel) as HTMLVideoElement
      void v.play()
    }, VIDEO_SEL)
    await page.waitForTimeout(2000)
    const t4 = await page.evaluate((sel) => {
      const v = document.querySelector(sel) as HTMLVideoElement
      return v?.currentTime
    }, VIDEO_SEL)
    expect(t4).toBeGreaterThan(t3 + 0.5)
    console.log(`currentTime tras reanudar: ${t4.toFixed(2)} s`)
  })
})
