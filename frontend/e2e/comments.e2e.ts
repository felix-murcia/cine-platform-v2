/**
 * Tests E2E de B6: lista, creacion, edicion y borrado de comentarios en el
 * detalle de pelicula.
 *
 * Alcance (commit 1 lista; commit 2 formulario; commit 3 editar/borrar):
 *  - GET /comments/movie/{movie_id}; orden del backend: created_at.desc()
 *    (mas reciente primero). Los tests no asumen posicion salvo decir que
 *    "aparece en la lista".
 *  - Con sesion: ver comentarios; Editar/Borrar solo en comentarios propios
 *    (o de admin).
 *  - Con sesion: crear (POST), editar (PUT) y borrar (DELETE), todos con CSRF.
 *  - Sin sesion: el detalle requiere sesion (redirige a /login).
 *
 * Usuarios reales de la base de datos E2E (scripts/seed_e2e.py), autenticados
 * a traves del mock OAuth2 (tests/e2e/oauth2_mock.py) con su `sub` real.
 * El globalSetup genera storageState para cada uno y los tests usan el
 * correspondiente: ana (propietario), otro (ajeno), admin.
 *
 * Ejecuta en los 3 proyectos de playwright.config.ts: Desktop Chrome,
 * Desktop Firefox, Pixel 5 movil.
 *
 * Requisitos previos (scripts/start_e2e.sh): postgres :5436, oauth2-mock
 * :9999, backend :5000, frontend :3001, y seed E2E ejecutado.
 */

import { test, expect, Page } from '@playwright/test'

const E2E_MOVIE_ID = '11111111-1111-1111-1111-111111111111'

const FRONTEND_URL = 'http://localhost:3001'

/** Contenedor del comentario que lleva el texto `texto`:
 *  El <p> con el texto es HIJO DIRECTO del contenedor del comentario
 *  (div.flex.flex-col.gap-2). Usamos .locator('..') para subir al padre. */
function contenedorComentario(page: Page, texto: string) {
  return page.getByText(texto).locator('..')
}

async function crearComentario(page: Page, texto: string): Promise<void> {
  await page.getByPlaceholder('Escribe tu comentario...').fill(texto)
  await page.getByRole('button', { name: /publicar/i }).click()
  await expect(page.getByText(texto)).toBeVisible()
}

async function editarComentario(page: Page, textoActual: string, textoNuevo: string): Promise<void> {
  await contenedorComentario(page, textoActual).getByRole('button', { name: 'Editar' }).click()
  await page.getByPlaceholder('Editar comentario...').fill(textoNuevo)
  await page.getByRole('button', { name: 'Guardar' }).click()
  await expect(page.getByText(textoNuevo)).toBeVisible()
  await expect(page.getByText(textoActual)).not.toBeVisible()
}

async function borrarComentario(page: Page, texto: string): Promise<void> {
  page.once('dialog', (dialog) => dialog.accept())
  const deletePromise = page.waitForResponse(
    (resp) => resp.url().includes('/api/v1/comments/') && resp.request().method() === 'DELETE',
  )
  const refetchPromise = page.waitForResponse(
    (resp) => resp.url().includes('/api/v1/comments/movie/') && resp.request().method() === 'GET',
  )
  await contenedorComentario(page, texto).getByRole('button', { name: 'Borrar' }).click()
  await deletePromise
  await refetchPromise
  await expect(page.getByText(texto)).not.toBeVisible({ timeout: 10000 })
}

/** Borra todos los comentarios NO seed de la pelicula via API (para limpiar antes de tests). */
async function resetComments(page: Page): Promise<void> {
  // IDs de los comentarios seed que NO se deben borrar
  const SEED_COMMENT_IDS = new Set([
    'aaaaaaaa-0000-4000-8000-000000000001', // ana: "Gran película"
    'bbbbbbbb-0000-4000-8000-000000000002', // otro: "El creador merece crédito"
  ])
  
  // Usar el APIRequestContext de la pagina y añadir cookies
  const cookies = await page.context().cookies()
  console.log('resetComments: cookies found:', cookies.length)
  for (const cookie of cookies) {
    await page.request.addCookies([cookie])
  }
  
  // Obtener CSRF token para las peticiones DELETE
  const csrfCookie = cookies.find(c => c.name === 'cine_csrf_token')
  const csrfToken = csrfCookie?.value
  
  const headers: Record<string, string> = {}
  if (csrfToken) {
    headers['X-CSRF-Token'] = csrfToken
  }
  
  const resp = await page.request.get(`${FRONTEND_URL}/api/v1/comments/movie/${E2E_MOVIE_ID}?limit=100&offset=0`, { headers })
  console.log('resetComments: GET comments status:', resp.status())
  if (resp.ok()) {
    const data = await resp.json()
    const toDelete = data.items.filter((c: { id: string }) => !SEED_COMMENT_IDS.has(c.id))
    console.log('resetComments: found', data.items.length, 'total,', toDelete.length, 'non-seed to delete')
    for (const c of toDelete) {
      const delResp = await page.request.delete(`${FRONTEND_URL}/api/v1/comments/${c.id}`, { headers })
      console.log('resetComments: DELETE', c.id, 'status:', delResp.status())
    }
  } else {
    console.log('resetComments: GET failed, body:', await resp.text())
  }
}

// =====================================================================
// TESTS SIN SESION (sin storageState = contexto limpio por defecto)
// =====================================================================

test.describe('Comentarios - sin sesion (lectura publica, acciones privadas)', () => {
  test('ve el detalle pero no la lista ni formulario de comentarios', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)
    await expect(page).not.toHaveURL(/.*\/login/)
    // Sin sesion: el detalle es visible, pero la seccion de comentarios
    // muestra mensaje de login en lugar de lista/formulario
    await expect(page.locator('text=Inicia sesión para comentar')).toBeVisible()
  })
})

// =====================================================================
// TESTS CON ANA (propietaria de "Gran película") - storageState ana.json
// =====================================================================

test.describe('Comentarios - con ana (autor)', () => {
  test.use({ storageState: 'e2e/.auth/ana.json' })
  test.describe.configure({ retries: 0 })

  test.beforeEach(async ({ page }) => {
    // Limpiar comentarios antes de cada test para que los seed queden en primera pagina
    await resetComments(page)
  })

  test('ve comentarios, botones en el suyo, no en el ajeno', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    // Esperar a que carguen los comentarios (el indicador de carga desaparece)
    await expect(page.locator('text=Cargando comentarios...')).toBeHidden({ timeout: 15000 })

    // Los dos comentarios seedados (ana + otro) son visibles
    await expect(page.getByText('Gran pel\u00edcula')).toBeVisible()
    await expect(page.getByText('El creador merece cr\u00e9dito')).toBeVisible()

    // Comentario de ana (sesion actual, es el autor): ve Editar y Borrar.
    const ana = contenedorComentario(page, 'Gran pel\u00edcula')
    await expect(ana.getByRole('button', { name: 'Editar' })).toHaveCount(1)
    await expect(ana.getByRole('button', { name: 'Borrar' })).toHaveCount(1)

    // Comentario de usuario ajeno: no ve botones
    const otro = contenedorComentario(page, 'El creador merece cr\u00e9dito')
    await expect(otro.getByRole('button', { name: 'Editar' })).toHaveCount(0)
    await expect(otro.getByRole('button', { name: 'Borrar' })).toHaveCount(0)
  })

  test('crear comentario nuevo aparece en la lista y textarea queda vacio', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    const textoNuevo = `Comentario nuevo E2E ${Date.now()}`
    await crearComentario(page, textoNuevo)

    // Aparece en la lista (orden del backend: mas reciente primero)
    await expect(page.getByText(textoNuevo)).toBeVisible()

    // El textarea queda vacio tras publicar
    await expect(page.getByPlaceholder('Escribe tu comentario...')).toHaveValue('')
  })

  test('textarea vacio -> boton Publicar deshabilitado (no se envia)', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    await expect(page.getByRole('button', { name: /publicar/i })).toBeDisabled()
  })

  test('editar comentario propio -> guardar -> texto actualizado', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    const textoActual = `Comentario para editar ${Date.now()}`
    const textoNuevo = `Comentario editado ${Date.now()}`
    await crearComentario(page, textoActual)

    await editarComentario(page, textoActual, textoNuevo)
  })

  test('editar comentario propio -> cancelar -> sin cambios', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    const textoActual = `Comentario para cancelar ${Date.now()}`
    await crearComentario(page, textoActual)

    await contenedorComentario(page, textoActual).getByRole('button', { name: 'Editar' }).click()
    await page.getByPlaceholder('Editar comentario...').fill('texto que se descarta')
    await page.getByRole('button', { name: 'Cancelar' }).click()

    // Vuelve a modo lectura con el texto original
    await expect(page.getByText(textoActual)).toBeVisible()
    await expect(page.getByPlaceholder('Editar comentario...')).not.toBeVisible()
    await expect(page.getByText('texto que se descarta')).not.toBeVisible()
  })

  test('borrar comentario propio -> confirmar -> desaparece', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    const texto = `Comentario para borrar ${Date.now()}`
    await crearComentario(page, texto)

    await borrarComentario(page, texto)
  })

  test('borrar comentario propio -> cancelar confirmacion -> sigue', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    const texto = `Comentario para no borrar ${Date.now()}`
    await crearComentario(page, texto)

    page.once('dialog', (dialog) => dialog.dismiss())
    await contenedorComentario(page, texto).getByRole('button', { name: 'Borrar' }).click()
    await expect(page.getByText(texto)).toBeVisible()
  })
})

// =====================================================================
// TESTS CON ADMIN (ve botones en ajeno) - storageState admin.json
// =====================================================================

test.describe('Comentarios - admin ve botones en ajeno', () => {
  test.use({ storageState: 'e2e/.auth/admin.json' })

  test.beforeEach(async ({ page }) => {
    // Limpiar comentarios antes de cada test para que los seed queden en primera pagina
    await resetComments(page)
  })

  test('ve botones Editar y Borrar en comentario ajeno (seed)', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    // Esperar a que carguen los comentarios
    await expect(page.locator('text=Cargando comentarios...')).toBeHidden({ timeout: 15000 })

    // El comentario de "otro" ya existe en el seed
    await expect(page.getByText('El creador merece cr\u00e9dito')).toBeVisible()

    // El admin ve botones Editar y Borrar en el comentario de otro
    const otro = contenedorComentario(page, 'El creador merece cr\u00e9dito')
    await expect(otro.getByRole('button', { name: 'Editar' })).toHaveCount(1)
    await expect(otro.getByRole('button', { name: 'Borrar' })).toHaveCount(1)
    // NO lo borra: el seed debe quedar intacto para otros tests/navegadores.
  })
})