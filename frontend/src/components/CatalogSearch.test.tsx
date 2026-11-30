import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '@/lib/api'
import { CatalogSearch } from './CatalogSearch'

const push = vi.fn()
vi.mock('next/navigation', () => ({ useRouter: () => ({ push }) }))
vi.mock('@/lib/api', () => ({ apiClient: { get: vi.fn() } }))

const mockGet = vi.mocked(apiClient.get)
const matrix = { id: 'm1', title: 'Matrix', year: 1999, genre: 'Acción', poster: '/api/v1/catalog/movies/m1/poster' }

const mostrar = (kind: 'movies' | 'series' = 'movies') =>
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <CatalogSearch kind={kind} />
      <p>fuera</p>
    </QueryClientProvider>,
  )

const abrir = () => fireEvent.click(screen.getByRole('button', { name: /buscar películas|buscar series/i }))
const escribir = (value: string) => fireEvent.change(screen.getByRole('combobox'), { target: { value } })

describe('buscador del catálogo (hallazgo 126)', () => {
  beforeEach(() => {
    push.mockReset()
    mockGet.mockReset()
    mockGet.mockResolvedValue({ items: [matrix] })
  })

  it('la lupa despliega la barra y le da el foco', () => {
    mostrar()
    expect(screen.queryByRole('combobox')).toBeNull()

    abrir()

    expect(document.activeElement).toBe(screen.getByRole('combobox'))
  })

  it('sugiere con carátula, título, año y género, y enlaza a la ficha', async () => {
    mostrar()
    abrir()
    escribir('matr')

    const sugerencia = await screen.findByRole('option', { name: /Matrix/ })

    expect(mockGet).toHaveBeenCalledTimes(1)
    expect(mockGet).toHaveBeenCalledWith('/catalog/movies/search?q=matr&limit=8')
    expect(sugerencia.textContent).toContain('1999 · Acción')
    expect(sugerencia.querySelector('a')?.getAttribute('href')).toBe('/movies/m1')
    expect(screen.getByTestId('poster-image').getAttribute('src')).toBe(matrix.poster)
  })

  it('en Series busca series por su nombre', async () => {
    mockGet.mockResolvedValue({ items: [{ id: 's1', name: 'Dark', poster: null }] })
    mostrar('series')
    abrir()
    escribir('da')

    const sugerencia = await screen.findByRole('option', { name: /Dark/ })

    expect(mockGet).toHaveBeenCalledWith('/catalog/series/search?q=da&limit=8')
    expect(sugerencia.querySelector('a')?.getAttribute('href')).toBe('/series/s1')
  })

  it('con una sola letra no busca', async () => {
    mostrar()
    abrir()
    escribir('m')
    await new Promise((resolve) => setTimeout(resolve, 350))

    expect(mockGet).not.toHaveBeenCalled()
    expect(screen.queryByRole('listbox')).toBeNull()
  })

  it.each([
    ['Sin coincidencias', () => mockGet.mockResolvedValue({ items: [] })],
    ['No se pudo buscar', () => mockGet.mockRejectedValue(new Error('API error 500: '))],
  ])('informa: %s', async (mensaje, preparar) => {
    preparar()
    mostrar()
    abrir()
    escribir('zz')

    expect(screen.getByRole('status').textContent).toBe('Buscando…')
    expect(await screen.findByText(mensaje)).toBeTruthy()
  })

  it('con las flechas y Enter abre la sugerencia elegida', async () => {
    mostrar()
    abrir()
    escribir('matr')
    await screen.findByRole('option', { name: /Matrix/ })

    fireEvent.keyDown(screen.getByRole('combobox'), { key: 'ArrowDown' })
    fireEvent.keyDown(screen.getByRole('combobox'), { key: 'Enter' })

    expect(push).toHaveBeenCalledWith('/movies/m1')
  })

  it.each([
    ['la ✕', () => fireEvent.click(screen.getByRole('button', { name: 'Cerrar búsqueda' }))],
    ['Escape', () => fireEvent.keyDown(screen.getByRole('combobox'), { key: 'Escape' })],
    ['un toque fuera', () => fireEvent.pointerDown(screen.getByText('fuera'))],
  ])('se cierra con %s', (_nombre, cerrar) => {
    mostrar()
    abrir()

    cerrar()

    expect(screen.queryByRole('combobox')).toBeNull()
  })
})
