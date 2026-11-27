import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, fireEvent, waitFor, screen } from '@testing-library/react'
import { configure } from '@testing-library/dom'
import AdminManagePage from './page'
import styles from './page.module.css'
import { useAuthStore } from '@/stores/authStore'
import { useUsers } from '@/components/useUsers'

// getByTestId/findByTestId buscará por el atributo HTML id
configure({ testIdAttribute: 'id' })

vi.mock('@/stores/authStore', () => ({
  useAuthStore: vi.fn(),
}))

vi.mock('@/components/useUsers', () => ({
  useUsers: vi.fn(),
  useCreateUser: vi.fn(() => ({ mutateAsync: vi.fn(), isPending: false })),
  useUpdateUser: vi.fn(() => ({ mutateAsync: vi.fn(), isPending: false })),
}))

const mockUseAuthStore = vi.mocked(useAuthStore)
const mockUseUsers = vi.mocked(useUsers)

const mockFetch = vi.fn()

beforeEach(() => {
  globalThis.fetch = mockFetch as any

  mockUseAuthStore.mockImplementation((selector?: any) => {
    const state = {
      user: { id: 'u1', email: 'admin@cine.test', username: 'admin', role: 'admin', is_active: true },
      isLoading: false,
    }
    return selector ? selector(state) : state
  })

  mockUseUsers.mockReturnValue({
    data: { items: [], total: 0, limit: 50, offset: 0 },
    isLoading: false,
    error: null,
    refetch: vi.fn(),
  } as any)
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('AdminManagePage (diseño idéntico al legacy)', () => {
  it('renderiza las 4 secciones con las clases CSS correctas', async () => {
    mockFetch.mockImplementation((url: any) => {
      const u = String(url)
      if (u.includes('/admin/stats')) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              success: true,
              movies: 120,
              series: 45,
              users: 8,
              storage_used: '1.2 TB',
              storage_percent: 45,
              storage_status: 'ok',
              optimizations: 12,
              compression_ratio: 38.5,
            }),
        })
      }
      if (u.includes('/admin/services')) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              success: true,
              services: {
                transmission: { ok: true, details: 'Activo' },
                database: { ok: true, details: 'Conectado' },
                disk: { ok: true, details: '120 GB libres' },
                prowlarr: { ok: true, details: 'Sincronizado' },
                jackett: { ok: true, details: 'Indexador activo' },
                ffmpeg: { ok: true, details: 'Listo' },
              },
            }),
        })
      }
      if (u.includes('/admin/jobs?active=true')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ success: true, jobs: [] }) })
      }
      if (u.includes('/admin/jobs?history=true')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ success: true, jobs: [] }) })
      }
      if (u.includes('/admin/propuestas')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve({ success: true, items: [] }) })
      }
      return Promise.resolve({ ok: false, json: () => Promise.resolve({ success: false }) })
    })

    render(<AdminManagePage />)

    // ── Estadísticas ──
    const statsGrid = await screen.findByTestId('stats-grid')
    expect(statsGrid).toHaveClass(styles.adminStats)
    // Cada tarjeta de estadisticas debe llevar la clase statCard
    const statCards = await screen.findAllByText(/^(Películas|Series|Usuarios|Almacenamiento|Optimizaciones|Ratio compresión)$/, { selector: 'p' })
    expect(statCards).toHaveLength(6)
    statCards.forEach((card) => {
      expect(card.closest(`div.${styles.statCard}`)).toBeInTheDocument()
    })
    await screen.findByTestId('stat-películas')
    await screen.findByTestId('stat-series')
    await screen.findByTestId('stat-usuarios')
    await screen.findByTestId('stat-almacenamiento')
    await screen.findByTestId('stat-optimizaciones')
    await screen.findByTestId('stat-ratio compresión')

    // ── Servicios ──
    const servicesGrid = await screen.findByTestId('services-grid')
    expect(servicesGrid).toHaveClass(styles.servicesGrid)
    // Cada tarjeta de servicio debe llevar la clase serviceCard
    const serviceCards = await screen.findAllByText(/^(Transmission|Base de Datos|Disco|Prowlarr|Jackett|FFmpeg API)$/, { selector: 'strong' })
    expect(serviceCards).toHaveLength(6)
    serviceCards.forEach((card) => {
      expect(card.closest(`div.${styles.serviceCard}`)).toBeInTheDocument()
    })
    await screen.findByTestId('svc-transmission')
    await screen.findByTestId('svc-database')
    await screen.findByTestId('svc-disk')
    await screen.findByTestId('svc-prowlarr')
    await screen.findByTestId('svc-jackett')
    await screen.findByTestId('svc-ffmpeg')

    // ── Optimizaciones ──
    expect(await screen.findByText('Optimizaciones', { selector: 'h2' })).toBeInTheDocument()
    const tabBtns = await screen.findAllByRole('button', { name: /^(Activos|Historial)$/ })
    expect(tabBtns).toHaveLength(2)
    expect(tabBtns[0]).toHaveClass(styles.tabBtn)

    // ── Usuarios ──
    expect(await screen.findByText('Usuarios', { selector: 'h2' })).toBeInTheDocument()
    const usersTable = await screen.findByTestId('users-table')
    expect(usersTable).toHaveClass(styles.dataTable)
    const usersWrap = usersTable.parentElement
    expect(usersWrap).toHaveClass(styles.tableWrap)
  })
})

describe('AdminManagePage: propuestas', () => {
  const item = {
    id: 'p1',
    titulo: 'Dune',
    username: 'ana',
    estado: 'pendiente',
    notas_admin: null,
    created_at: '2026-03-02T10:00:00+00:00',
  }

  beforeEach(() => {
    document.cookie = 'cine_csrf_token=abc'
    mockFetch.mockReset()
    mockFetch.mockImplementation((url: any, init?: RequestInit) => {
      if (init?.method === 'DELETE') {
        return Promise.resolve({ ok: true, status: 204 })
      }
      const items = String(url).includes('/admin/propuestas') ? [item] : []
      return Promise.resolve({
        ok: true,
        status: 200,
        json: () => Promise.resolve({ success: true, items, jobs: [] }),
      })
    })
  })

  const llamada = (method: string) =>
    mockFetch.mock.calls.find(([, init]) => init?.method === method)

  it('cambia el estado enviando el token CSRF', async () => {
    render(<AdminManagePage />)
    await screen.findByText('Dune')

    fireEvent.change(screen.getByDisplayValue('pendiente'), {
      target: { value: 'revisada' },
    })

    await waitFor(() => expect(llamada('PUT')).toBeDefined())
    const [url, init] = llamada('PUT')!
    expect(url).toBe('/api/v1/admin/propuestas/p1')
    expect(init.headers['X-CSRF-Token']).toBe('abc')
  })

  it('elimina con CSRF y quita la fila', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    render(<AdminManagePage />)
    await screen.findByText('Dune')

    fireEvent.click(screen.getByTitle('Eliminar'))

    await waitFor(() => expect(screen.queryByText('Dune')).toBeNull())
    expect(llamada('DELETE')![1].headers['X-CSRF-Token']).toBe('abc')
  })

  it('si no se guarda el estado, conserva el anterior y lo avisa', async () => {
    mockFetch.mockImplementation((url: any, init?: RequestInit) => {
      const items = String(url).includes('/admin/propuestas') ? [item] : []
      return Promise.resolve({
        ok: init?.method !== 'PUT',
        status: init?.method === 'PUT' ? 500 : 200,
        json: () => Promise.resolve({ success: true, items, jobs: [] }),
      })
    })
    render(<AdminManagePage />)
    await screen.findByText('Dune')
    const selector = screen.getByDisplayValue('pendiente') as HTMLSelectElement

    fireEvent.change(selector, { target: { value: 'revisada' } })

    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo guardar')
    expect(selector.value).toBe('pendiente')
  })
})
