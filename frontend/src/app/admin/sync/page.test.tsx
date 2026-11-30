import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react'
import SyncPage from './page'

vi.mock('@/lib/api', () => ({
  apiClient: { post: vi.fn() },
}))

import { apiClient } from '@/lib/api'

const mockPost = vi.mocked(apiClient.post)

beforeEach(() => {
  vi.clearAllMocks()
})

describe('SyncPage', () => {
  it('llama a POST /admin/sync y muestra el resumen de IMDB', async () => {
    mockPost.mockResolvedValue({
      processed: 10,
      created: 2,
      updated: 0,
      skipped: 8,
      deleted: 0,
      errors: [],
      imdb_success: 1,
      imdb_failures: 1,
    })

    render(<SyncPage />)
    fireEvent.click(screen.getByRole('button', { name: 'Sincronizar' }))

    await waitFor(() => expect(mockPost).toHaveBeenCalledWith('/admin/sync'))
    expect(await screen.findByText('Datos de IMDb: 1 bien, 1 fallos')).toBeInTheDocument()
    expect(screen.getByText('Completado').className).toContain('toneOk')
    expect(screen.getByText('10 revisados · 8 sin cambios · 0 actualizados')).toBeInTheDocument()
  })

  it('deshabilita el botón mientras sincroniza', async () => {
    mockPost.mockReturnValue(new Promise(() => {}))

    render(<SyncPage />)
    fireEvent.click(screen.getByRole('button', { name: 'Sincronizar' }))

    expect(screen.getByRole('button', { name: /sincronizando/i })).toBeDisabled()
  })
})

describe('SyncPage - rediseño (hallazgo 134)', () => {
  const sincronizar = () => fireEvent.click(screen.getByRole('button', { name: 'Sincronizar' }))

  it('avisa antes de empezar de que quita lo que ya no está en disco', () => {
    render(<SyncPage />)

    expect(screen.getByText('Quita lo que ya no está en disco')).toBeInTheDocument()
    expect(screen.getAllByText('Sincronizar catálogo')).toHaveLength(1)
  })

  it('muestra las quitadas y pliega los errores', async () => {
    mockPost.mockResolvedValue({ deleted: 3, errors: [{ file: '/a/peli.mkv', error: 'roto' }] })
    render(<SyncPage />)
    sincronizar()

    expect((await screen.findByText('quitadas')).previousSibling?.textContent).toBe('3')
    expect(screen.getByText('Con errores').className).toContain('toneWarn')
    expect(screen.getByText('Ver errores').closest('details')).not.toHaveAttribute('open')
  })

  it.each([
    ['API error 409: {"detail":"Ya hay una sincronización en curso"}', 'Ya hay una sincronización en curso'],
    ['Failed to fetch', 'No se pudo completar la sincronización'],
  ])('explica el fallo en español: %s', async (mensaje, texto) => {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    mockPost.mockRejectedValue(new Error(mensaje))
    render(<SyncPage />)
    sincronizar()

    expect(await screen.findByText(texto)).toBeInTheDocument()
    expect(screen.getByText('Error').className).toContain('toneError')
  })

  it('muestra el tiempo transcurrido mientras trabaja', () => {
    vi.useFakeTimers()
    mockPost.mockReturnValue(new Promise(() => {}))
    render(<SyncPage />)
    sincronizar()
    act(() => { vi.advanceTimersByTime(65000) })

    expect(screen.getByRole('timer').textContent).toBe('1:05')
    vi.useRealTimers()
  })
})
