import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { MovieForm } from '@/components/MovieForm'
import { apiClient } from '@/lib/api'
import { useRouter, useParams } from 'next/navigation'

vi.mock('@/lib/api', () => ({
  apiClient: {
    post: vi.fn(),
    put: vi.fn(),
  },
}))

vi.mock('next/navigation', () => ({
  useRouter: vi.fn(),
  useParams: vi.fn(),
}))

const mockPost = vi.mocked(apiClient.post)
const mockPut = vi.mocked(apiClient.put)
const mockUseRouter = vi.mocked(useRouter)
const mockUseParams = vi.mocked(useParams)

const mockRouter = { 
  push: vi.fn(),
  back: vi.fn(),
  forward: vi.fn(),
  refresh: vi.fn(),
  replace: vi.fn(),
  prefetch: vi.fn(),
}

const renderWithProviders = (component: React.ReactElement, { initialData }: { initialData?: any } = {}) => {
  return render(
    <QueryClientProvider client={queryClient}>
      {component}
    </QueryClientProvider>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
  mockUseRouter.mockReturnValue(mockRouter)
  mockUseParams.mockReturnValue({})
})

describe('MovieForm', () => {
  it('renderiza formulario en modo crear con campos vacíos', () => {
    renderWithProviders(<MovieForm />)

    expect(screen.getByLabelText(/título \*/i)).toHaveValue('')
    // input type="number" may render empty string or 0 initially
    const yearInput = screen.getByLabelText(/año/i)
    expect(yearInput).toBeInTheDocument()
    expect(screen.getByLabelText(/poster \(url\)/i)).toHaveValue('')
    expect(screen.getByLabelText(/sinopsis/i)).toHaveValue('')
    expect(screen.getByLabelText(/género/i)).toHaveValue('')
    expect(screen.getByLabelText(/director/i)).toHaveValue('')
  })

  it('renderiza formulario en modo editar con datos iniciales', () => {
    mockUseParams.mockReturnValue({ id: 'movie-123' })

    const initialData = {
      title: 'El Padrino',
      year: '1972',
      poster: 'https://example.com/poster.jpg',
      plot: 'Una historia de mafia',
      genre: 'Drama, Crimen',
      director: 'Francis Ford Coppola',
    }

    renderWithProviders(<MovieForm initialData={initialData} />)

    expect(screen.getByLabelText(/título \*/i)).toHaveValue('El Padrino')
    // input type="number" returns number
    expect(screen.getByLabelText(/año/i)).toHaveValue(1972)
    expect(screen.getByLabelText(/poster \(url\)/i)).toHaveValue('https://example.com/poster.jpg')
    expect(screen.getByLabelText(/sinopsis/i)).toHaveValue('Una historia de mafia')
    expect(screen.getByLabelText(/género/i)).toHaveValue('Drama, Crimen')
    expect(screen.getByLabelText(/director/i)).toHaveValue('Francis Ford Coppola')
  })

  it('valida que title es obligatorio', async () => {
    renderWithProviders(<MovieForm />)

    const submitBtn = screen.getByRole('button', { name: /crear película/i })
    fireEvent.click(submitBtn)

    await waitFor(() => {
      expect(screen.getByText(/el título es obligatorio/i)).toBeInTheDocument()
    })

    expect(mockPost).not.toHaveBeenCalled()
  })

  it('valida year fuera de rango', async () => {
    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Test Movie' } })
    fireEvent.change(screen.getByLabelText(/año/i), { target: { value: '1800' } })

    const submitBtn = screen.getByRole('button', { name: /crear película/i })
    fireEvent.click(submitBtn)

    await waitFor(() => {
      expect(screen.getByText(/año inválido/i)).toBeInTheDocument()
    })

    expect(mockPost).not.toHaveBeenCalled()
  })

  it('valida poster URL inválida', async () => {
    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Test Movie' } })
    fireEvent.change(screen.getByLabelText(/poster \(url\)/i), { target: { value: 'no-es-url' } })

    const submitBtn = screen.getByRole('button', { name: /crear película/i })
    fireEvent.click(submitBtn)

    await waitFor(() => {
      expect(screen.getByText(/url inválida/i)).toBeInTheDocument()
    })

    expect(mockPost).not.toHaveBeenCalled()
  })

  it('crea película con campos válidos y omite vacíos', async () => {
    mockPost.mockResolvedValue({ id: 'new-id', title: 'Test Movie' })

    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Test Movie' } })
    fireEvent.change(screen.getByLabelText(/año/i), { target: { value: '2024' } })
    fireEvent.change(screen.getByLabelText(/poster \(url\)/i), { target: { value: 'https://example.com/poster.jpg' } })
    fireEvent.change(screen.getByLabelText(/sinopsis/i), { target: { value: 'Test plot' } })
    fireEvent.change(screen.getByLabelText(/género/i), { target: { value: 'Drama' } })
    fireEvent.change(screen.getByLabelText(/director/i), { target: { value: 'Test Director' } })

    const submitBtn = screen.getByRole('button', { name: /crear película/i })
    fireEvent.click(submitBtn)

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        '/catalog/movies',
        expect.objectContaining({
          title: 'Test Movie',
          year: 2024,
          poster: 'https://example.com/poster.jpg',
          plot: 'Test plot',
          genre: 'Drama',
          director: 'Test Director',
        })
      )
    })
  })

  it('crea película omitiendo campos vacíos del body', async () => {
    mockPost.mockResolvedValue({ id: 'new-id', title: 'Minimal Movie' })

    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Minimal Movie' } })
    // year, poster, plot, genre, director left empty

    const submitBtn = screen.getByRole('button', { name: /crear película/i })
    fireEvent.click(submitBtn)

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        '/catalog/movies',
        expect.objectContaining({
          title: 'Minimal Movie',
        })
      )
      // Verify empty fields are NOT in the payload
      const callArgs = mockPost.mock.calls[0]
      const payload = callArgs[1] as Record<string, any>
      expect(payload).not.toHaveProperty('year')
      expect(payload).not.toHaveProperty('poster')
      expect(payload).not.toHaveProperty('plot')
      expect(payload).not.toHaveProperty('genre')
      expect(payload).not.toHaveProperty('director')
    })
  })

  it('edita película enviando PUT con movieId', async () => {
    mockUseParams.mockReturnValue({ id: 'movie-456' })
    mockPut.mockResolvedValue({ id: 'movie-456', title: 'Updated Movie' })

    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Updated Movie' } })
    fireEvent.change(screen.getByLabelText(/año/i), { target: { value: '2023' } })

    const submitBtn = screen.getByRole('button', { name: /actualizar película/i })
    fireEvent.click(submitBtn)

    await waitFor(() => {
      expect(mockPut).toHaveBeenCalledWith(
        '/catalog/movies/movie-456',
        expect.objectContaining({
          title: 'Updated Movie',
          year: 2023,
        })
      )
    })
  })

  it('muestra error de servidor y conserva datos del formulario', async () => {
    mockPost.mockRejectedValue({
      response: { data: { detail: 'Error de validación del servidor' } },
    })

    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Test Movie' } })
    fireEvent.change(screen.getByLabelText(/año/i), { target: { value: '2024' } })

    const submitBtn = screen.getByRole('button', { name: /crear película/i })
    fireEvent.click(submitBtn)

    await waitFor(() => {
      expect(screen.getByText(/error de validación del servidor/i)).toBeInTheDocument()
    })

    // Form data should be preserved
    expect(screen.getByLabelText(/título \*/i)).toHaveValue('Test Movie')
    // input type="number" can return number or string
    expect(screen.getByLabelText(/año/i)).toHaveValue(2024)
  })

  it('muestra estado de carga durante submit', async () => {
    let resolvePromise: (value: any) => void
    const promise = new Promise((resolve) => { resolvePromise = resolve })
    mockPost.mockReturnValue(promise)

    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Test Movie' } })

    const submitBtn = screen.getByRole('button', { name: /crear película/i })
    fireEvent.click(submitBtn)

    expect(screen.getByRole('button', { name: /guardando\.\.\./i })).toBeInTheDocument()
    expect(submitBtn).toBeDisabled()

    resolvePromise!({ id: 'new-id', title: 'Test Movie' })
    await waitFor(() => {
      expect(screen.getByText(/película creada/i)).toBeInTheDocument()
    })
  })

  it('redirige a /admin/catalog tras crear con éxito', async () => {
    mockPost.mockResolvedValue({ id: 'new-id', title: 'Test Movie' })

    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Test Movie' } })

    const submitBtn = screen.getByRole('button', { name: /crear película/i })
    fireEvent.click(submitBtn)

    await waitFor(() => {
      expect(mockRouter.push).toHaveBeenCalledWith('/admin/catalog')
    })
  })
})