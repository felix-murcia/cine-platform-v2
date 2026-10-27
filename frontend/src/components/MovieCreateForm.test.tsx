import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MovieCreateForm } from '@/components/MovieCreateForm'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    post: vi.fn(),
  },
}))

const mockPost = vi.mocked(apiClient.post)

beforeEach(() => {
  vi.clearAllMocks()
})

describe('MovieCreateForm', () => {
  it('renderiza campos del formulario', () => {
    render(<MovieCreateForm />)

    expect(screen.getByLabelText(/título/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/año/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/género/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/poster/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /crear película/i })).toBeInTheDocument()
  })

  it('envía payload correcto a la API al crear', async () => {
    mockPost.mockResolvedValue({ id: 'm1', title: 'Nueva Película' } as any)

    render(<MovieCreateForm />)

    fireEvent.change(screen.getByLabelText(/título/i), { target: { value: 'Nueva Película' } })
    fireEvent.change(screen.getByLabelText(/año/i), { target: { value: '2024' } })
    fireEvent.change(screen.getByLabelText(/género/i), { target: { value: 'Drama' } })
    fireEvent.click(screen.getByRole('button', { name: /crear película/i }))

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith('/catalog/movies', expect.objectContaining({
        title: 'Nueva Película',
        year: 2024,
        genre: 'Drama',
      }))
    })
  })

  it('muestra mensaje de éxito tras crear', async () => {
    mockPost.mockResolvedValue({ id: 'm1', title: 'Nueva Película' } as any)

    render(<MovieCreateForm />)

    fireEvent.change(screen.getByLabelText(/título/i), { target: { value: 'Nueva Película' } })
    fireEvent.click(screen.getByRole('button', { name: /crear película/i }))

    await waitFor(() => {
      expect(screen.getByText(/película creada/i)).toBeInTheDocument()
    })
  })

  it('no envía con título vacío', async () => {
    render(<MovieCreateForm />)

    fireEvent.click(screen.getByRole('button', { name: /crear película/i }))

    expect(mockPost).not.toHaveBeenCalled()
  })
})
