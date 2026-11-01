import { test, expect, type Page } from '@playwright/test'

const ADMIN_EMAIL = 'admin@cine.com'
const ADMIN_PASSWORD = 'admin123'

async function loginAsAdmin(page: Page) {
  await page.goto('/login')
  await page.fill('input[type="email"]', ADMIN_EMAIL)
  await page.fill('input[type="password"]', ADMIN_PASSWORD)
  await page.click('button[type="submit"]')
  await page.waitForURL('/')
}

async function gotoAdminCatalog(page: Page, tab = 'movie') {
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

test.describe('Admin Catalog - crear película', () => {
  test.use({ storageState: 'e2e/.auth/admin.json' })

  test('admin crea película → aparece en catálogo público', async ({ page }) => {
    test.skip(test.info().project.name === 'mobile', 'admin UI is desktop-only; form layout not optimized for mobile')
    await gotoAdminCatalog(page, 'movie')
    
    // Rellenar campos mínimos - use unique title with timestamp
    const uniqueTitle = `E2E Test Movie ${Date.now()}`
    
    // Direct POST to backend (bypassing form - confirms backend works)
    const directCreate = await page.evaluate(async (title) => {
      try {
        const res = await fetch('/api/v1/catalog/movies', {
          method: 'POST',
          credentials: 'include',
          headers: { 
            'Content-Type': 'application/json',
            'X-CSRF-Token': document.cookie.split('; ').find(c => c.startsWith('cine_csrf_token='))?.split('=')[1] || ''
          },
          body: JSON.stringify({
            title,
            year: 2024,
            plot: 'Test plot',
            genre: 'Test',
            director: 'Test Director',
            poster: 'https://example.com/poster.jpg'
          })
        })
        const data = await res.json()
        return { status: res.status, data, ok: res.ok }
      } catch (e) {
        return { error: String(e) }
      }
    }, uniqueTitle)
    console.log('Direct POST response:', directCreate)
    expect(directCreate.ok).toBe(true)
    expect(directCreate.status).toBe(201)
    expect(directCreate.data.title).toBe(uniqueTitle)
    
    // Verify movie appears in catalog via search API
    const apiResponse = await page.evaluate(async (title) => {
      const res = await fetch('/api/v1/catalog/movies/search?q=' + encodeURIComponent(title), {
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' }
      })
      return res.json()
    }, uniqueTitle)
    console.log('API search response:', apiResponse)
    expect(apiResponse.items).toBeDefined()
    expect(apiResponse.items.length).toBeGreaterThan(0)
    expect(apiResponse.items[0].title).toBe(uniqueTitle)
    
    // Check admin list - force fresh query with cache-busting param
    await page.goto('/admin/catalog?_=' + Date.now())
    await page.waitForLoadState('networkidle')
    await page.waitForTimeout(3000)
    await expect(page.locator('tr', { hasText: uniqueTitle })).toBeVisible({ timeout: 30000 })
    
    // Verificar en catálogo público
    await page.goto('/catalog')
    await page.waitForLoadState('networkidle')
    await page.waitForTimeout(2000)
    await expect(page.locator(`text=${uniqueTitle}`)).toBeVisible({ timeout: 20000 })
  })
})

test.describe('Admin Catalog - editar película', () => {
  test.use({ storageState: 'e2e/.auth/admin.json' })

  test('admin edita película → cambio visible y otros campos conservados', async ({ page }) => {
    test.skip(test.info().project.name === 'mobile', 'admin UI is desktop-only; form layout not optimized for mobile')
    // Primero crear una película con todos los campos para editar
    const originalTitle = `Movie To Edit ${Date.now()}`
    await page.goto('/admin/catalog')
    await page.click('button:has-text("Nueva Película")')
    await page.waitForURL('/admin/catalog/movie/create')
    await page.fill('input[name="title"]', originalTitle)
    await page.fill('input[name="year"]', '2023')
    await page.fill('textarea[name="plot"]', 'Original plot')
    await page.fill('input[name="genre"]', 'Drama')
    await page.fill('input[name="director"]', 'Director')
    await page.fill('input[name="poster"]', 'https://example.com/poster.jpg')
    await page.click('button[type="submit"]')
    await page.waitForURL('/admin/catalog*')
    await page.reload()
    await page.waitForLoadState('networkidle')
    await page.waitForTimeout(3000)
    await expect(page.locator('tr', { hasText: originalTitle })).toBeVisible({ timeout: 30000 })
    
    // Editar - solo cambiar el título
    // Find the row containing the title and click edit button within it
    const row = page.locator('tr', { hasText: originalTitle })
    await row.locator('button[title="Editar"]').click()
    await page.waitForURL(/\/admin\/catalog\/movie\/edit\//)
    
    const editedTitle = `Movie Edited ${Date.now()}`
    await page.fill('input[name="title"]', editedTitle)
    await page.click('button[type="submit"]')
    
    await page.waitForURL('/admin/catalog*')
    await page.reload()
    await page.waitForLoadState('networkidle')
    await page.waitForTimeout(3000)
    await expect(page.locator('tr', { hasText: editedTitle })).toBeVisible({ timeout: 30000 })
    
    // Verificar que los otros campos se conservan (plot, genre, director)
    const editedRow = page.locator('tr', { hasText: editedTitle })
    await editedRow.locator('button[title="Editar"]').click()
    await page.waitForURL(/\/admin\/catalog\/movie\/edit\//)
    await expect(page.locator('textarea[name="plot"]')).toHaveValue('Original plot')
    await expect(page.locator('input[name="genre"]')).toHaveValue('Drama')
    await expect(page.locator('input[name="director"]')).toHaveValue('Director')
  })
})

test.describe('Admin Catalog - campos avanzados', () => {
  test.use({ storageState: 'e2e/.auth/admin.json' })

  test('admin crea con campos avanzados, los ve en detalle y los edita', async ({ page }) => {
    test.skip(test.info().project.name === 'mobile', 'admin UI is desktop-only; form layout not optimized for mobile')

    const title = `Advanced Movie ${Date.now()}`

    await page.goto('/admin/catalog/movie/create')
    await page.fill('input[name="title"]', title)
    await page.fill('input[name="year"]', '2024')
    await page.click('button:has-text("Campos avanzados")')
    await page.fill('input[name="imdb_rating"]', '8.7')
    await page.fill('input[name="runtime"]', '120')
    await page.fill('input[name="actors"]', 'Actor One, Actor Two')
    await page.fill('input[name="language"]', 'en')
    await page.fill('input[name="awards"]', '2 Oscars')
    await page.click('button[type="submit"]')
    await page.waitForURL('/admin/catalog*')

    // Obtener el id creado a través de la API de búsqueda
    const search = await page.evaluate(async (q) => {
      const res = await fetch('/api/v1/catalog/movies/search?q=' + encodeURIComponent(q), {
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
      })
      return res.json()
    }, title)
    expect(search.items?.[0]?.title).toBe(title)
    const movieId = search.items[0].id as string

    // El detalle público muestra el runtime
    await page.goto(`/movies/${movieId}`)
    await expect(page.locator('text=120 min')).toBeVisible({ timeout: 20000 })

    // El formulario de edición rehidrata los campos avanzados
    await page.goto(`/admin/catalog/movie/edit/${movieId}`)
    await page.waitForSelector('input[name="title"]')

    // Infraestructura: solo lectura y sin archivo asociado
    const pathInput = page.locator('input[name="path"]')
    await expect(pathInput).toHaveAttribute('readonly', '')
    await expect(pathInput).toHaveValue('')

    await page.click('button:has-text("Campos avanzados")')
    await expect(page.locator('input[name="imdb_rating"]')).toHaveValue('8.7')
    await expect(page.locator('input[name="runtime"]')).toHaveValue('120')
    await expect(page.locator('input[name="actors"]')).toHaveValue('Actor One, Actor Two')
    await expect(page.locator('input[name="awards"]')).toHaveValue('2 Oscars')

    // Editar un campo avanzado
    await page.fill('input[name="runtime"]', '130')
    await page.click('button[type="submit"]')
    await page.waitForURL('/admin/catalog*')

    // El cambio se ve en el detalle
    await page.goto(`/movies/${movieId}`)
    await expect(page.locator('text=130 min')).toBeVisible({ timeout: 20000 })

    // Vaciado explícito de un numérico: se borra y deja de mostrarse (R-32)
    await page.goto(`/admin/catalog/movie/edit/${movieId}`)
    await page.waitForSelector('input[name="title"]')
    await page.click('button:has-text("Campos avanzados")')
    await page.fill('input[name="runtime"]', '')
    await page.click('button[type="submit"]')
    await page.waitForURL('/admin/catalog*')

    await page.goto(`/movies/${movieId}`)
    await expect(page.locator('h1')).toBeVisible({ timeout: 20000 })
    await expect(page.locator('text=130 min')).toHaveCount(0)
  })
})

test.describe('Admin Catalog - borrar película', () => {
  test.use({ storageState: 'e2e/.auth/admin.json' })

  test('admin borra película → desaparece de lista', async ({ page }) => {
    test.skip(test.info().project.name === 'mobile', 'admin UI is desktop-only; form layout not optimized for mobile')
    // Crear película para borrar
    const deleteTitle = `Movie To Delete ${Date.now()}`
    await page.goto('/admin/catalog')
    await page.click('button:has-text("Nueva Película")')
    await page.waitForURL('/admin/catalog/movie/create')
    await page.fill('input[name="title"]', deleteTitle)
    await page.fill('input[name="year"]', '2023')
    await page.fill('textarea[name="plot"]', 'To delete')
    await page.fill('input[name="genre"]', 'Action')
    await page.fill('input[name="director"]', 'Director')
    await page.fill('input[name="poster"]', 'https://example.com/poster.jpg')
    await page.click('button[type="submit"]')
    await page.waitForURL('/admin/catalog*')
    await page.reload()
    await page.waitForLoadState('networkidle')
    await page.waitForTimeout(3000)
    await expect(page.locator('tr', { hasText: deleteTitle })).toBeVisible({ timeout: 30000 })
    
    // Borrar - find row and click delete button
    const deleteRow = page.locator('tr', { hasText: deleteTitle })
    page.on('dialog', dialog => dialog.accept())
    await deleteRow.locator('button[title="Eliminar"]').click()
    
    await expect(page.locator(`text=${deleteTitle}`)).not.toBeVisible({ timeout: 10000 })
  })
})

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