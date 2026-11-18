/** Setup global E2E: genera storageState con JWTs de larga duración para cada usuario.
 *  No usa OAuth2 redirect; firma JWTs directamente con el SECRET_KEY del entorno E2E.
 *  Guarda: e2e/.auth/ana.json, e2e/.auth/otro.json, e2e/.auth/admin.json
 */
import { chromium } from 'playwright'
import jwt from 'jsonwebtoken'
import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))

const E2E_SECRET_KEY = 'e2e-session-secret-key-change-in-ci'
const FRONTEND_URL = 'http://localhost:3001'
const CSRF_TOKEN_ANA = 'csrf-ana-e2e-test'
const CSRF_TOKEN_OTRO = 'csrf-otro-e2e-test'
const CSRF_TOKEN_ADMIN = 'csrf-admin-e2e-test'

// Usuarios del seed E2E (scripts/seed_e2e.py)
const USERS = [
  { name: 'ana', id: '00000000-0000-4000-8000-000000000001', email: 'ana@example.com', username: 'ana', role: 'user', roles: ['ROLE_USER'], csrf: CSRF_TOKEN_ANA },
  { name: 'otro', id: '00000000-0000-4000-8000-000000000002', email: 'otro@example.com', username: 'otro', role: 'user', roles: ['ROLE_USER'], csrf: CSRF_TOKEN_OTRO },
  { name: 'admin', id: '00000000-0000-4000-8000-000000000003', email: 'admin@example.com', username: 'admin', role: 'admin', roles: ['ROLE_ADMIN'], csrf: CSRF_TOKEN_ADMIN },
]

function makeJwt(user: typeof USERS[0], ttlHours = 1): string {
  const now = Math.floor(Date.now() / 1000)
  return jwt.sign(
    {
      sub: user.id,
      id: user.id,
      email: user.email,
      username: user.username,
      role: user.role,
      roles: user.roles,
      iss: 'cine-platform',
      aud: 'cine-platform-api',
      exp: now + ttlHours * 3600,
      iat: now,
    },
    E2E_SECRET_KEY,
    { algorithm: 'HS256' },
  )
}

async function globalSetup() {
  const browser = await chromium.launch()
  const context = await browser.newContext()

  for (const user of USERS) {
    const page = await context.newPage()
    const accessToken = makeJwt(user, 1) // 1 hora

    // Cookie de acceso (path=/ para que se envíe en todas las peticiones).
    // Usamos domain=localhost para que se envíe tanto a frontend (3001) como API (5000).
    await context.addCookies([
      {
        name: 'cine_access_token',
        value: accessToken,
        domain: 'localhost',
        path: '/',
        expires: -1,
        httpOnly: true,
        secure: false,
        sameSite: 'Lax',
      },
      // Cookie CSRF (legible por JS, path=/)
      {
        name: 'cine_csrf_token',
        value: user.csrf,
        domain: 'localhost',
        path: '/',
        expires: -1,
        httpOnly: false,
        secure: false,
        sameSite: 'Lax',
      },
    ])

    // Verificar que la sesión funciona
    await page.goto(FRONTEND_URL)
    await page.waitForURL(FRONTEND_URL + '/', { timeout: 10000 })

    // Guardar storageState
    const authDir = path.join(__dirname, '.auth')
    if (!fs.existsSync(authDir)) {
      fs.mkdirSync(authDir, { recursive: true })
    }
    await context.storageState({ path: path.join(authDir, `${user.name}.json`) })
    console.log(`storageState guardado: e2e/.auth/${user.name}.json`)

    await page.close()
  }

  await browser.close()
}

export default globalSetup