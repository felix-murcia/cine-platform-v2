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
  // El frontend hace DELETE a /api/v1/comments/{id} y luego refetch GET /comments/movie/{id}.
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

// =====================================================================
// TESTS SIN SESION (sin storageState = contexto limpio por defecto)
// =====================================================================

test.describe('Comentarios - sin sesion', () => {
  test('redirige a /login (detalle protegido, no expone lista ni formulario)', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)
    await expect(page).toHaveURL(/.*\/login/)
  })
})

// =====================================================================
// TESTS CON ANA (propietaria de "Gran película") - storageState ana.json
// =====================================================================

test.describe('Comentarios - con ana (autor)', () => {
  test.use({ storageState: 'e2e/.auth/ana.json' })
  test.describe.configure({ retries: 0 })

  test('ve comentarios, botones en el suyo, no en el ajeno', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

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

  test('ve botones Editar y Borrar en comentario ajeno (seed)', async ({ page }) => {
    await page.goto(`${FRONTEND_URL}/movies/${E2E_MOVIE_ID}`)

    // El comentario de "otro" ya existe en el seed
    await expect(page.getByText('El creador merece cr\u00e9dito')).toBeVisible()

    // El admin ve botones Editar y Borrar en el comentario de otro
    const otro = contenedorComentario(page, 'El creador merece cr\u00e9dito')
    await expect(otro.getByRole('button', { name: 'Editar' })).toHaveCount(1)
    await expect(otro.getByRole('button', { name: 'Borrar' })).toHaveCount(1)
    // NO lo borra: el seed debe quedar intacto para otros tests/navegadores.
  })
})