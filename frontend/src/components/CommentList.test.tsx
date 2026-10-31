import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { CommentList } from '@/components/CommentList'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)

const renderWithQueryClient = (component: React.ReactElement) => {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
})

const comentariosMock = {
  items: [
    {
      id: 'c1',
      user_id: 'u1',
      username: 'ana',
      movie_id: 'm1',
      movie_title: 'Matrix',
      comment_text: 'Gran película',
      created_at: '2024-01-01T00:00:00Z',
    },
    {
      id: 'c2',
      user_id: 'u2',
      username: 'luis',
      movie_id: 'm1',
      movie_title: 'Matrix',
      comment_text: 'Me gustó mucho',
      created_at: '2024-01-02T00:00:00Z',
    },
  ],
  total: 2,
  limit: 20,
  offset: 0,
}

describe('CommentList', () => {
  it('renderiza lista de comentarios de una película', async () => {
    mockGet.mockResolvedValue(comentariosMock as any)

    renderWithQueryClient(<CommentList movieId="m1" />)

    await waitFor(() => {
      expect(screen.getByText('ana')).toBeInTheDocument()
      expect(screen.getByText('luis')).toBeInTheDocument()
      expect(screen.getByText('Gran película')).toBeInTheDocument()
      expect(screen.getByText('Me gustó mucho')).toBeInTheDocument()
    })

    expect(mockGet).toHaveBeenCalledWith(
      expect.stringContaining('/comments/movie/m1')
    )
  })

  it('muestra estado vacío cuando no hay comentarios', async () => {
    mockGet.mockResolvedValue({
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
    } as any)

    renderWithQueryClient(<CommentList movieId="m1" />)

    await waitFor(() => {
      expect(screen.getByText(/no hay comentarios/i)).toBeInTheDocument()
    })
  })

  it('usuario autor ve botones editar y borrar en su propio comentario', async () => {
    mockGet.mockResolvedValue(comentariosMock as any)
    const currentUser = { id: 'u1', role: 'ROLE_USER' }

    renderWithQueryClient(
      <CommentList movieId="m1" currentUser={currentUser} />
    )

    await waitFor(() => {
      expect(screen.getByText('Gran película')).toBeInTheDocument()
    })

    // El comentario de ana (u1) tiene botones; el de luis (u2) no.
    const anaRow = screen.getByText('Gran película').closest('div')
    expect(anaRow).toBeInTheDocument()
    expect(anaRow).toContainElement(screen.getByText('Editar'))
    expect(anaRow).toContainElement(screen.getByText('Borrar'))
  })

  it('usuario no autor NO ve botones en comentario ajeno', async () => {
    mockGet.mockResolvedValue(comentariosMock as any)
    const currentUser = { id: 'u99', role: 'ROLE_USER' }

    renderWithQueryClient(
      <CommentList movieId="m1" currentUser={currentUser} />
    )

    await waitFor(() => {
      expect(screen.getByText('Gran película')).toBeInTheDocument()
    })

    expect(screen.queryByText('Editar')).not.toBeInTheDocument()
    expect(screen.queryByText('Borrar')).not.toBeInTheDocument()
  })

  it('admin ve botones editar y borrar en todos los comentarios', async () => {
    mockGet.mockResolvedValue(comentariosMock as any)
    const currentUser = { id: 'u99', role: 'ROLE_ADMIN' }

    renderWithQueryClient(
      <CommentList movieId="m1" currentUser={currentUser} />
    )

    await waitFor(() => {
      expect(screen.getByText('Gran película')).toBeInTheDocument()
    })

    // Dos comentarios -> dos botones Editar y dos Borrar
    const editarButtons = screen.getAllByText('Editar')
    const borrarButtons = screen.getAllByText('Borrar')
    expect(editarButtons.length).toBe(2)
    expect(borrarButtons.length).toBe(2)
  })

  it('sin sesión no muestra botones ni formulario, muestra mensaje de login', async () => {
    mockGet.mockResolvedValue(comentariosMock as any)

    renderWithQueryClient(<CommentList movieId="m1" />)

    await waitFor(() => {
      expect(screen.getByText('Gran película')).toBeInTheDocument()
    })

    expect(screen.queryByText('Editar')).not.toBeInTheDocument()
    expect(screen.queryByText('Borrar')).not.toBeInTheDocument()
    expect(screen.getByText(/inicia sesión para comentar/i)).toBeInTheDocument()
    expect(screen.getByText(/iniciar sesión/i)).toBeInTheDocument()
  })
})
