import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
import { CommentForm } from '@/components/CommentForm'
import { apiClient } from '@/lib/api'
import { useAuthStore } from '@/stores/authStore'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

const mockPost = vi.mocked(apiClient.post)

const renderWithQueryClient = (component: React.ReactElement) => {
  return render(
    <QueryClientProvider client={queryClient}>{component}</QueryClientProvider>
  )
}

const mockUser = {
  id: 'u1',
  email: 'ana@example.com',
  username: 'ana',
  role: 'ROLE_USER',
}

beforeEach(() => {
  vi.clearAllMocks()
  queryClient.clear()
  vi.spyOn(useAuthStore, 'getState').mockReturnValue({
    user: mockUser,
    isAuthenticated: true,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
    setLoading: vi.fn(),
  } as any)
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('CommentForm', () => {
  const getTextarea = () => screen.getByPlaceholderText('Escribe un comentario…')
  const getButton = () => screen.getByRole('button')

  it('envia POST con movie_id y comment_text, limpia el textarea y invalida la query de la lista', async () => {
    mockPost.mockResolvedValue(undefined)
    const invalidateSpy = vi.spyOn(queryClient, 'invalidateQueries')

    renderWithQueryClient(<CommentForm movieId="m1" />)

    const textarea = getTextarea()
    fireEvent.change(textarea, { target: { value: 'Gran película' } })
    fireEvent.click(getButton())

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith('/comments', {
        movie_id: 'm1',
        comment_text: 'Gran película',
        movie_title: '',
        is_spoiler: false,
      })
    })

    await waitFor(() => {
      expect(textarea).toHaveValue('')
    })

    expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['comments', 'm1'] })
  })

  it('no envia POST si el texto esta vacio', async () => {
    mockPost.mockResolvedValue(undefined)

    renderWithQueryClient(<CommentForm movieId="m1" />)

    fireEvent.click(getButton())

    expect(mockPost).not.toHaveBeenCalled()
    expect(getButton()).toBeDisabled()
  })

  it('muestra mensaje de error y conserva el texto cuando falla la red', async () => {
    mockPost.mockRejectedValue(new Error('Network error'))

    renderWithQueryClient(<CommentForm movieId="m1" />)

    const textarea = getTextarea()
    fireEvent.change(textarea, { target: { value: 'Texto largo que no debe perderse' } })
    fireEvent.click(getButton())

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(
        /No se pudo publicar el comentario/
      )
    })

    // El texto se conserva para reintentar
    expect(textarea).toHaveValue('Texto largo que no debe perderse')

    // El boton queda habilitado para reintentar
    await waitFor(() => {
      expect(getButton()).not.toBeDisabled()
    })
  })

  it('deshabilita el boton mientras esta enviando (evita doble submit)', async () => {
    let resolvePost: () => void = () => {}
    const postPromise = new Promise<void>((resolve) => {
      resolvePost = resolve
    })
    mockPost.mockReturnValue(postPromise as any)

    renderWithQueryClient(<CommentForm movieId="m1" />)

    const textarea = getTextarea()
    fireEvent.change(textarea, { target: { value: 'Comentario de prueba' } })
    fireEvent.click(getButton())

    // Mientras esta enviando, el boton esta deshabilitado (evita doble submit)
    expect(getButton()).toBeDisabled()

    // Liberar el POST para no dejar promesas colgadas
    resolvePost()
    await act(async () => {})
  })
})
