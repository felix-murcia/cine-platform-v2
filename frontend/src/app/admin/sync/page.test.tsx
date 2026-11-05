import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import SyncPage from './page'

vi.mock('@/components/AdminLayout', () => ({
  default: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}))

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
    fireEvent.click(screen.getByRole('button', { name: /iniciar sincronización/i }))

    await waitFor(() => expect(mockPost).toHaveBeenCalledWith('/admin/sync'))
    expect(await screen.findByText(/fallos de imdb/i)).toBeInTheDocument()
    expect(screen.getByText('1')).toBeInTheDocument()
  })

  it('deshabilita el botón mientras sincroniza', async () => {
    mockPost.mockReturnValue(new Promise(() => {}))

    render(<SyncPage />)
    fireEvent.click(screen.getByRole('button', { name: /iniciar sincronización/i }))

    expect(screen.getByRole('button', { name: /sincronizando/i })).toBeDisabled()
  })
})
