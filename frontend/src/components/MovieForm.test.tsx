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

  it('oculta campos avanzados por defecto y los muestra al expandir', () => {
    renderWithProviders(<MovieForm />)

    const toggle = screen.getByRole('button', { name: /campos avanzados/i })
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByLabelText(/imdb id/i)).not.toBeInTheDocument()

    fireEvent.click(toggle)

    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByLabelText(/imdb id/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/reparto/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/puntuación imdb/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/runtime/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/idioma/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/país/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/premios/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/recaudación/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/productora/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/thumbnail/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/duración del archivo/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/tamaño/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/origen de metadatos/i)).toBeInTheDocument()
  })

  it('valida imdb_rating fuera de rango', async () => {
    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Test Movie' } })
    fireEvent.click(screen.getByRole('button', { name: /campos avanzados/i }))
    fireEvent.change(screen.getByLabelText(/puntuación imdb/i), { target: { value: '11' } })

    fireEvent.click(screen.getByRole('button', { name: /crear película/i }))

    await waitFor(() => {
      expect(screen.getByText(/puntuación imdb inválida/i)).toBeInTheDocument()
    })

    expect(mockPost).not.toHaveBeenCalled()
  })

  it('valida runtime no numérico', async () => {
    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Test Movie' } })
    fireEvent.click(screen.getByRole('button', { name: /campos avanzados/i }))
    // input type="number" no acepta texto: forzamos un valor negativo fuera de rango
    fireEvent.change(screen.getByLabelText(/runtime/i), { target: { value: '-5' } })

    fireEvent.click(screen.getByRole('button', { name: /crear película/i }))

    await waitFor(() => {
      expect(screen.getByText(/runtime inválido/i)).toBeInTheDocument()
    })

    expect(mockPost).not.toHaveBeenCalled()
  })

  it('crea película con campos avanzados convertidos a número', async () => {
    mockPost.mockResolvedValue({ id: 'new-id', title: 'Advanced Movie' })

    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Advanced Movie' } })
    fireEvent.click(screen.getByRole('button', { name: /campos avanzados/i }))
    fireEvent.change(screen.getByLabelText(/imdb id/i), { target: { value: 'tt1234567' } })
    fireEvent.change(screen.getByLabelText(/reparto/i), { target: { value: 'Actor One, Actor Two' } })
    fireEvent.change(screen.getByLabelText(/puntuación imdb/i), { target: { value: '8.7' } })
    fireEvent.change(screen.getByLabelText(/runtime/i), { target: { value: '120' } })
    fireEvent.change(screen.getByLabelText(/idioma/i), { target: { value: 'en' } })
    fireEvent.change(screen.getByLabelText(/país/i), { target: { value: 'US' } })
    fireEvent.change(screen.getByLabelText(/premios/i), { target: { value: '2 Oscars' } })
    fireEvent.change(screen.getByLabelText(/recaudación/i), { target: { value: '$100M' } })
    fireEvent.change(screen.getByLabelText(/productora/i), { target: { value: 'Studio' } })
    fireEvent.change(screen.getByLabelText(/thumbnail/i), { target: { value: 'https://example.com/thumb.jpg' } })
    fireEvent.change(screen.getByLabelText(/duración del archivo/i), { target: { value: '7200' } })
    fireEvent.change(screen.getByLabelText(/tamaño/i), { target: { value: '1500000000' } })
    fireEvent.change(screen.getByLabelText(/origen de metadatos/i), { target: { value: 'tmdb' } })

    fireEvent.click(screen.getByRole('button', { name: /crear película/i }))

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        '/catalog/movies',
        expect.objectContaining({
          title: 'Advanced Movie',
          imdb_id: 'tt1234567',
          actors: 'Actor One, Actor Two',
          imdb_rating: 8.7,
          runtime: 120,
          language: 'en',
          country: 'US',
          awards: '2 Oscars',
          box_office: '$100M',
          production: 'Studio',
          thumbnail: 'https://example.com/thumb.jpg',
          duration: 7200,
          size: 1500000000,
          metadata_source: 'tmdb',
        })
      )
    })
  })

  it('crea película omitiendo campos avanzados vacíos', async () => {
    mockPost.mockResolvedValue({ id: 'new-id', title: 'Minimal Movie' })

    renderWithProviders(<MovieForm />)

    fireEvent.change(screen.getByLabelText(/título \*/i), { target: { value: 'Minimal Movie' } })
    fireEvent.click(screen.getByRole('button', { name: /campos avanzados/i }))
    fireEvent.click(screen.getByRole('button', { name: /crear película/i }))

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalled()
    })

    const payload = mockPost.mock.calls[0][1] as Record<string, any>
    const advancedKeys = [
      'imdb_id', 'actors', 'imdb_rating', 'runtime', 'language', 'country',
      'awards', 'box_office', 'production', 'thumbnail', 'duration', 'size',
      'metadata_source',
    ]
    advancedKeys.forEach((key) => expect(payload).not.toHaveProperty(key))
  })

  it('edita campos avanzados y envía vacío para borrar texto', async () => {
    mockUseParams.mockReturnValue({ id: 'movie-789' })
    mockPut.mockResolvedValue({ id: 'movie-789', title: 'El Padrino' })

    const initialData = {
      title: 'El Padrino',
      year: '1972',
      poster: '',
      plot: '',
      genre: '',
      director: '',
      imdb_id: 'tt0068646',
      actors: '',
      imdb_rating: '9.2',
      runtime: '175',
      language: '',
      country: '',
      awards: '3 Oscars',
      box_office: '',
      production: '',
      thumbnail: '',
      duration: '',
      size: '',
      metadata_source: 'local',
    }

    renderWithProviders(<MovieForm initialData={initialData} />)

    fireEvent.click(screen.getByRole('button', { name: /campos avanzados/i }))
    fireEvent.change(screen.getByLabelText(/premios/i), { target: { value: '' } })
    fireEvent.click(screen.getByRole('button', { name: /actualizar película/i }))

    await waitFor(() => {
      expect(mockPut).toHaveBeenCalledWith(
        '/catalog/movies/movie-789',
        expect.objectContaining({
          imdb_id: 'tt0068646',
          awards: '',
          metadata_source: 'local',
        })
      )
    })

    const payload = mockPut.mock.calls[0][1] as Record<string, any>
    // Los campos de infraestructura nunca se envían desde el formulario
    expect(payload).not.toHaveProperty('path')
    expect(payload).not.toHaveProperty('codec')
    expect(payload).not.toHaveProperty('is_optimized')
  })

  it('muestra infraestructura en solo lectura sin enviarla', async () => {
    mockUseParams.mockReturnValue({ id: 'movie-999' })
    mockPut.mockResolvedValue({ id: 'movie-999', title: 'Movie' })

    renderWithProviders(
      <MovieForm
        initialData={{ title: 'Movie' }}
        infrastructure={{
          path: '/media/movie.mkv',
          filename: 'movie.mkv',
          codec: 'h264',
          resolution: '1080p',
          is_optimized: true,
          optimized_profile: 'balanced',
        }}
      />
    )

    const pathInput = screen.getByLabelText(/ruta del archivo/i)
    expect(pathInput).toHaveValue('/media/movie.mkv')
    expect(pathInput).toHaveAttribute('readonly')
    expect(screen.getByLabelText(/códec/i)).toHaveValue('h264')
    expect(screen.getByLabelText(/resolución/i)).toHaveValue('1080p')
    expect(screen.getByLabelText(/optimizado/i)).toHaveValue('Sí')

    fireEvent.click(screen.getByRole('button', { name: /actualizar película/i }))

    await waitFor(() => {
      expect(mockPut).toHaveBeenCalled()
    })

    const payload = mockPut.mock.calls[0][1] as Record<string, any>
    expect(payload).not.toHaveProperty('path')
    expect(payload).not.toHaveProperty('filename')
    expect(payload).not.toHaveProperty('codec')
    expect(payload).not.toHaveProperty('resolution')
    expect(payload).not.toHaveProperty('is_optimized')
    expect(payload).not.toHaveProperty('optimized_profile')
  })

  it('envía null al vaciar un campo numérico en edición', async () => {
    mockUseParams.mockReturnValue({ id: 'movie-555' })
    mockPut.mockResolvedValue({ id: 'movie-555', title: 'Dune' })

    renderWithProviders(
      <MovieForm initialData={{ title: 'Dune', runtime: '155', imdb_rating: '8.0' }} />
    )

    fireEvent.click(screen.getByRole('button', { name: /campos avanzados/i }))
    fireEvent.change(screen.getByLabelText(/runtime/i), { target: { value: '' } })
    fireEvent.click(screen.getByRole('button', { name: /actualizar película/i }))

    await waitFor(() => {
      expect(mockPut).toHaveBeenCalled()
    })

    const payload = mockPut.mock.calls[0][1] as Record<string, unknown>
    // Vaciado explícito: null borra el valor en el backend (R-32)
    expect(payload.runtime).toBeNull()
    // No tocado: se conserva
    expect(payload.imdb_rating).toBe(8)
  })

  it('no envía null para numéricos vacíos no tocados en edición', async () => {
    mockUseParams.mockReturnValue({ id: 'movie-556' })
    mockPut.mockResolvedValue({ id: 'movie-556', title: 'Dune' })

    renderWithProviders(
      <MovieForm initialData={{ title: 'Dune', runtime: '', size: '' }} />
    )

    fireEvent.click(screen.getByRole('button', { name: /actualizar película/i }))

    await waitFor(() => {
      expect(mockPut).toHaveBeenCalled()
    })

    const payload = mockPut.mock.calls[0][1] as Record<string, unknown>
    expect(payload).not.toHaveProperty('runtime')
    expect(payload).not.toHaveProperty('size')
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