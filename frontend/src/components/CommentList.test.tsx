import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { CommentList } from '@/components/CommentList'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}))

const mockGet = vi.mocked(apiClient.get)
const mockPut = vi.mocked(apiClient.put)
const mockDelete = vi.mocked(apiClient.delete)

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
    const currentUser = { id: 'u99', role: 'admin' }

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

  describe('edicion y borrado de comentarios', () => {
    const currentUser = { id: 'u1', role: 'user' }

    beforeEach(() => {
      mockPut.mockResolvedValue(undefined)
      mockDelete.mockResolvedValue(undefined)
      vi.spyOn(window, 'confirm').mockReturnValue(true)
    })

    afterEach(() => {
      vi.restoreAllMocks()
    })

    it('entrar en modo edicion muestra el textarea con el texto actual', async () => {
      mockGet.mockResolvedValue(comentariosMock as any)

      renderWithQueryClient(<CommentList movieId="m1" currentUser={currentUser} />)

      await waitFor(() => {
        expect(screen.getByText('Gran película')).toBeInTheDocument()
      })

      await screen.getByRole('button', { name: 'Editar' }).click()

      expect(screen.getByPlaceholderText('Editar comentario...')).toHaveValue(
        'Gran película'
      )
      expect(screen.getByRole('button', { name: 'Guardar' })).toBeInTheDocument()
      expect(screen.getByRole('button', { name: 'Cancelar' })).toBeInTheDocument()
    })

    it('guardar llama a PUT, sale de modo edicion y actualiza la lista', async () => {
      const actualizado = {
        ...comentariosMock,
        items: comentariosMock.items.map((c) =>
          c.id === 'c1' ? { ...c, comment_text: 'Texto actualizado' } : c
        ),
      }
      mockGet
        .mockResolvedValueOnce(comentariosMock as any)
        .mockResolvedValueOnce(actualizado as any)

      renderWithQueryClient(<CommentList movieId="m1" currentUser={currentUser} />)

      await waitFor(() => {
        expect(screen.getByText('Gran película')).toBeInTheDocument()
      })

      await screen.getByRole('button', { name: 'Editar' }).click()
      const textarea = screen.getByPlaceholderText('Editar comentario...')
      fireEvent.change(textarea, { target: { value: 'Texto actualizado' } })
      await screen.getByRole('button', { name: 'Guardar' }).click()

      await waitFor(() => {
        expect(mockPut).toHaveBeenCalledWith('/comments/c1', {
          movie_id: 'm1',
          comment_text: 'Texto actualizado',
        })
      })

      // Refetch tras guardar muestra el texto actualizado
      await waitFor(() => {
        expect(screen.getByText('Texto actualizado')).toBeInTheDocument()
      })
      expect(screen.queryByPlaceholderText('Editar comentario...')).not.toBeInTheDocument()
    })

    it('cancelar vuelve a modo lectura sin llamar a PUT', async () => {
      mockGet.mockResolvedValue(comentariosMock as any)

      renderWithQueryClient(<CommentList movieId="m1" currentUser={currentUser} />)

      await waitFor(() => {
        expect(screen.getByText('Gran película')).toBeInTheDocument()
      })

      await screen.getByRole('button', { name: 'Editar' }).click()
      const textarea = screen.getByPlaceholderText('Editar comentario...')
      fireEvent.change(textarea, { target: { value: 'Texto cambiado' } })
      await screen.getByRole('button', { name: 'Cancelar' }).click()

      expect(mockPut).not.toHaveBeenCalled()
      expect(screen.queryByPlaceholderText('Editar comentario...')).not.toBeInTheDocument()
      expect(screen.getByText('Gran película')).toBeInTheDocument()
    })

    it('texto vacio deshabilita Guardar y no llama a PUT', async () => {
      mockGet.mockResolvedValue(comentariosMock as any)

      renderWithQueryClient(<CommentList movieId="m1" currentUser={currentUser} />)

      await waitFor(() => {
        expect(screen.getByText('Gran película')).toBeInTheDocument()
      })

      await screen.getByRole('button', { name: 'Editar' }).click()
      const textarea = screen.getByPlaceholderText('Editar comentario...')
      fireEvent.change(textarea, { target: { value: '' } })

      const guardar = screen.getByRole('button', { name: 'Guardar' })
      expect(guardar).toBeDisabled()
      expect(mockPut).not.toHaveBeenCalled()
    })

    it('error de red mantiene modo edicion y conserva el texto', async () => {
      mockGet.mockResolvedValue(comentariosMock as any)
      mockPut.mockRejectedValue(new Error('Network error'))

      renderWithQueryClient(<CommentList movieId="m1" currentUser={currentUser} />)

      await waitFor(() => {
        expect(screen.getByText('Gran película')).toBeInTheDocument()
      })

      await screen.getByRole('button', { name: 'Editar' }).click()
      const textarea = screen.getByPlaceholderText('Editar comentario...')
      fireEvent.change(textarea, { target: { value: 'Texto que se conserva' } })
      await screen.getByRole('button', { name: 'Guardar' }).click()

      await waitFor(() => {
        expect(screen.getByRole('alert')).toHaveTextContent(/No se pudo guardar/i)
      })
      expect(mockPut).toHaveBeenCalled()
      expect(screen.getByPlaceholderText('Editar comentario...')).toHaveValue(
        'Texto que se conserva'
      )
      expect(screen.getByRole('button', { name: 'Guardar' })).toBeInTheDocument()
    })

    it('borrar con confirmacion llama a DELETE y quita el comentario', async () => {
      const sinAna = {
        ...comentariosMock,
        items: comentariosMock.items.filter((c) => c.id !== 'c1'),
        total: 1,
      }
      mockGet
        .mockResolvedValueOnce(comentariosMock as any)
        .mockResolvedValueOnce(sinAna as any)

      renderWithQueryClient(<CommentList movieId="m1" currentUser={currentUser} />)

      await waitFor(() => {
        expect(screen.getByText('Gran película')).toBeInTheDocument()
      })

      await screen.getByRole('button', { name: 'Borrar' }).click()

      await waitFor(() => {
        expect(mockDelete).toHaveBeenCalledWith('/comments/c1')
      })

      await waitFor(() => {
        expect(screen.queryByText('Gran película')).not.toBeInTheDocument()
      })
    })

    it('cancelar confirmacion no llama a DELETE', async () => {
      vi.spyOn(window, 'confirm').mockReturnValue(false)
      mockGet.mockResolvedValue(comentariosMock as any)

      renderWithQueryClient(<CommentList movieId="m1" currentUser={currentUser} />)

      await waitFor(() => {
        expect(screen.getByText('Gran película')).toBeInTheDocument()
      })

      await screen.getByRole('button', { name: 'Borrar' }).click()

      expect(mockDelete).not.toHaveBeenCalled()
      expect(screen.getByText('Gran película')).toBeInTheDocument()
    })

    it('error de borrado muestra mensaje y el comentario sigue en la lista', async () => {
      mockGet.mockResolvedValue(comentariosMock as any)
      mockDelete.mockRejectedValue(new Error('Network error'))

      renderWithQueryClient(<CommentList movieId="m1" currentUser={currentUser} />)

      await waitFor(() => {
        expect(screen.getByText('Gran película')).toBeInTheDocument()
      })

      await screen.getByRole('button', { name: 'Borrar' }).click()

      await waitFor(() => {
        expect(screen.getByRole('alert')).toHaveTextContent(/No se pudo borrar/i)
      })
      expect(mockDelete).toHaveBeenCalledWith('/comments/c1')
      expect(screen.getByText('Gran película')).toBeInTheDocument()
    })

    it('solo un comentario en edicion a la vez', async () => {
      const admin = { id: 'u99', role: 'admin' }
      mockGet.mockResolvedValue(comentariosMock as any)

      renderWithQueryClient(<CommentList movieId="m1" currentUser={admin} />)

      await waitFor(() => {
        expect(screen.getByText('Gran película')).toBeInTheDocument()
      })

      const editars = screen.getAllByRole('button', { name: 'Editar' })
      expect(editars.length).toBe(2)

      await editars[0].click() // c1 entra en edicion
      expect(screen.getByPlaceholderText('Editar comentario...')).toHaveValue(
        'Gran película'
      )

      await editars[1].click() // c2 entra en edicion, c1 cierra sin guardar
      expect(screen.getByPlaceholderText('Editar comentario...')).toHaveValue(
        'Me gustó mucho'
      )
      expect(screen.queryByText('Gran película')).toBeInTheDocument()
    })
  })
})
