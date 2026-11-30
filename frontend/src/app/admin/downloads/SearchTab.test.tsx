import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { readFileSync } from 'node:fs'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { apiClient } from '@/lib/api'
import { SearchTab } from './SearchTab'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
}))

const mockPost = vi.mocked(apiClient.post)

function renderSearch() {
  return render(<SearchTab />)
}

afterEach(() => {
  vi.clearAllMocks()
})

describe('SearchTab (pestaña Buscar)', () => {
  beforeEach(() => {
    mockPost.mockResolvedValue([])
  })

  it('renderiza input de búsqueda y botón Buscar', () => {
    renderSearch()
    expect(screen.getByPlaceholderText(/buscar/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /buscar/i })).toBeInTheDocument()
  })

  it('llama a POST /search/torrents con {query, limit: 20} al buscar', async () => {
    mockPost.mockResolvedValue([])
    renderSearch()
    const input = screen.getByPlaceholderText(/buscar/i)
    fireEvent.change(input, { target: { value: 'The Matrix' } })
    fireEvent.click(screen.getByRole('button', { name: /buscar/i }))
    await (new Promise((r) => setTimeout(r, 50)) as unknown as void)
    expect(
      mockPost.mock.calls.some(
        ([p, b]) =>
          String(p) === '/search/torrents' &&
          (b as { query: string; limit: number }).query === 'The Matrix' &&
          (b as { query: string; limit: number }).limit === 20
      )
    ).toBe(true)
  })

  it('muestra los resultados en tabla: título, indexer, seeders, leechers, tamaño, Descargar', async () => {
    mockPost.mockResolvedValue([
      {
        guid: 'g1',
        title: 'The Matrix 1999',
        indexer: 'Prowlarr',
        size: 1_500_000_000,
        seeders: 12,
        leechers: 3,
        magnet_url: 'magnet:?xt=urn:btih:abc',
        torrent_url: null,
      },
    ])
    renderSearch()
    fireEvent.change(screen.getByPlaceholderText(/buscar/i), {
      target: { value: 'Matrix' },
    })
    fireEvent.click(screen.getByRole('button', { name: /buscar/i }))
    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
      expect(screen.getByText('Prowlarr')).toBeInTheDocument()
      expect(screen.getByText('12')).toBeInTheDocument()
      expect(screen.getByText('3')).toBeInTheDocument()
      expect(screen.getByText('1430.51 MB')).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /descargar/i })).toBeInTheDocument()
    })
  })

  it('envuelve la tabla de resultados en un contenedor scrollable para móvil', async () => {
    mockPost.mockResolvedValue([
      {
        guid: 'g1',
        title: 'The Matrix 1999',
        indexer: 'Prowlarr',
        size: 1_500_000_000,
        seeders: 12,
        leechers: 3,
        magnet_url: 'magnet:?xt=urn:btih:abc',
        torrent_url: null,
      },
    ])
    const { container } = renderSearch()
    fireEvent.change(screen.getByPlaceholderText(/buscar/i), {
      target: { value: 'Matrix' },
    })
    fireEvent.click(screen.getByRole('button', { name: /buscar/i }))
    await waitFor(() => {
      expect(screen.getByText('The Matrix 1999')).toBeInTheDocument()
    })
    const resultsWrapper = container.querySelector('div[class*="tableWrapper"]')
    expect(resultsWrapper).toBeInTheDocument()
  })

  it('al hacer clic en Descargar llama a POST /downloads/torrents con source', async () => {
    mockPost.mockResolvedValue([
      {
        guid: 'g1',
        title: 'The Matrix 1999',
        indexer: 'Prowlarr',
        size: 1_500_000_000,
        seeders: 12,
        leechers: 3,
        magnet_url: 'magnet:?xt=urn:btih:abc',
        torrent_url: null,
      },
    ])
    renderSearch()
    fireEvent.change(screen.getByPlaceholderText(/buscar/i), {
      target: { value: 'Matrix' },
    })
    fireEvent.click(screen.getByRole('button', { name: /buscar/i }))
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /descargar/i })).toBeInTheDocument()
    })
    fireEvent.click(screen.getByRole('button', { name: /descargar/i }))
    await waitFor(() => {
      expect(
        mockPost.mock.calls.some(([p]) =>
          String(p).includes('/downloads/torrents') && String(p).includes('source=')
        )
      ).toBe(true)
    })
  })
})

describe('SearchTab — error del backend', () => {
  beforeEach(() => {
    mockPost.mockReset()
  })

  it('muestra el detalle del backend cuando ningún indexador responde', async () => {
    mockPost.mockRejectedValue(
      new Error('API error 503: {"detail":"prowlarr no disponible: HTTP 400"}')
    )
    renderSearch()
    fireEvent.change(screen.getByPlaceholderText(/buscar/i), {
      target: { value: 'Matrix' },
    })
    fireEvent.click(screen.getByRole('button', { name: /buscar/i }))
    await waitFor(() => {
      expect(
        screen.getByText(/prowlarr no disponible: HTTP 400/)
      ).toBeInTheDocument()
    })
  })
})

describe('SearchTab en móvil (hallazgo 110)', () => {
  it('cada dato lleva su etiqueta para mostrarse como tarjeta', async () => {
    mockPost.mockResolvedValue([
      { guid: 'g1', title: 'Dune', indexer: 'idx', size: 1048576, seeders: 5, leechers: 2, magnet_url: 'magnet:?x', torrent_url: null },
    ])
    renderSearch()
    fireEvent.change(screen.getByPlaceholderText(/buscar/i), { target: { value: 'Dune' } })
    fireEvent.click(screen.getByRole('button', { name: /^buscar$/i }))

    const row = (await screen.findByText('Dune')).closest('tr') as HTMLElement
    expect(Array.from(row.querySelectorAll('td[data-label]'), (td) => td.getAttribute('data-label'))).toEqual([
      'Indexer', 'Seeders', 'Leechers', 'Tamaño',
    ])
  })

  it('por debajo de 768px la tabla se apila y no desplaza en horizontal', () => {
    const css = readFileSync('src/app/admin/downloads/page.module.css', 'utf8')
    const block = css.slice(css.indexOf('/* ── RESULTADOS COMO TARJETAS'))

    expect(block).toMatch(/@media \(max-width: 768px\)/)
    expect(block).toMatch(/\.resultsTable\s*\{[^}]*min-width: 0/)
    expect(block).toContain('content: attr(data-label)')
  })
})
