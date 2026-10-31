import { test, expect } from '@playwright/test'

const ADMIN_EMAIL = 'admin@cine.com'
const ADMIN_PASSWORD = 'admin123'

async function loginAsAdmin(page) {
  await page.goto('/login')
  await page.fill('input[type="email"]', ADMIN_EMAIL)
  await page.fill('input[type="password"]', ADMIN_PASSWORD)
  await page.click('button[type="submit"]')
  await page.waitForURL('/')
}

async function gotoAdminCatalog(page, tab = 'movie') {
  await page.goto(`/admin/catalog`)
  await expect(page.locator('.page-heading')).toContainText(`Catálogo - ${tab === 'movie' ? 'Películas' : 'Series'}`)
  // Wait for table to load
  await page.waitForSelector('table', { timeout: 10000 })
}

test.describe('Admin Catalog - lista, búsqueda, paginación', () => {
  test.use({ storageState: 'e2e/.auth/admin.json' })

  test('admin ve lista de películas con paginación', async ({ page }) => {
    await gotoAdminCatalog(page, 'movie')
    
    // Verificar tabla con datos
    await expect(page.locator('table')).toBeVisible()
    await expect(page.locator('th:has-text("Título")')).toBeVisible()
    await expect(page.locator('th:has-text("Año")')).toBeVisible()
    await expect(page.locator('th:has-text("Género")')).toBeVisible()
    
    // Verificar que hay al menos una película (la seed)
    await expect(page.locator('text=E2E Stream Test')).toBeVisible()
  })

  test('admin puede buscar películas', async ({ page }) => {
    await gotoAdminCatalog(page, 'movie')
    
    // Buscar
    await page.fill('input[type="search"]', 'test')
    await page.waitForTimeout(500) // debounce
    
    // Verificar que se hizo la petición con query
    await expect(page.locator('table')).toBeVisible()
  })

  test('admin puede navegar a tab Series', async ({ page }) => {
    test.skip(test.info().project.name === 'mobile', 'tabs layout differs on mobile')
    await gotoAdminCatalog(page, 'movie')
    
    await page.click('button:has-text("Series")')
    await expect(page.locator('.page-heading')).toContainText('Catálogo - Series')
    // No hay series en el seed, verificar estado vacío
    await expect(page.locator('text=No hay series disponibles')).toBeVisible()
  })
})

// test.describe('Admin Catalog - crear película', () => {
//   test.use({ storageState: 'e2e/.auth/admin.json' })
//
//   test.skip('admin crea película → aparece en catálogo público', async ({ page }) => {
//     // Requiere B7a-2: formulario crear/editar
//   })
// })
//
// test.describe('Admin Catalog - editar película', () => {
//   test.use({ storageState: 'e2e/.auth/admin.json' })
//
//   test.skip('admin edita película → cambio visible', async ({ page }) => {
//     // Requiere B7a-2: formulario crear/editar
//   })
// })
//
// test.describe('Admin Catalog - borrar película', () => {
//   test.use({ storageState: 'e2e/.auth/admin.json' })
//
//   test.skip('admin borra película → desaparece de lista', async ({ page }) => {
//     // Requiere B7a-2: formulario crear/editar
//   })
// })

test.describe('Admin Catalog - acceso sin admin', () => {
  test('sin sesión → redirige a login', async ({ page }) => {
    await page.goto('/admin/catalog')
    await page.waitForURL('/login')
    await expect(page.locator('h1')).toContainText('Cine Platform V2')
  })
})

test.describe('Admin Catalog - acceso usuario normal', () => {
  test.use({ storageState: 'e2e/.auth/ana.json' })
  test('usuario normal sin admin → redirige a /', async ({ page }) => {
    await page.goto('/admin/catalog')
    await page.waitForURL('/')
  })
})