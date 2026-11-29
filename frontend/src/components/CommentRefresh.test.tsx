/** La lista se refresca con el QueryClient que monte la pagina (hallazgo 91). */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { CommentForm } from '@/components/CommentForm'
import { CommentList } from '@/components/CommentList'
import { apiClient } from '@/lib/api'
import { useAuthStore } from '@/stores/authStore'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), put: vi.fn(), delete: vi.fn() },
}))

const comentario = {
  id: 'c1',
  user_id: 'u1',
  movie_id: 'm1',
  comment_text: 'Gran película',
}

function montar() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <CommentList movieId="m1" currentUser={{ id: 'u1', role: 'user' }} />
      <CommentForm movieId="m1" />
    </QueryClientProvider>,
  )
  return screen.findByText('Gran película')
}

const lecturas = () => vi.mocked(apiClient.get).mock.calls.length

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(apiClient.get).mockResolvedValue({ items: [comentario], total: 1 })
  useAuthStore.setState({ user: { id: 'u1' } as never, isAuthenticated: true })
  vi.spyOn(window, 'confirm').mockReturnValue(true)
})

describe('refresco de comentarios', () => {
  it('vuelve a pedir la lista tras publicar', async () => {
    await montar()

    fireEvent.change(screen.getByPlaceholderText('Escribe un comentario…'), {
      target: { value: 'Nuevo' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Publicar' }))

    await waitFor(() => expect(lecturas()).toBe(2))
  })

  it('vuelve a pedir la lista tras editar', async () => {
    await montar()

    fireEvent.click(screen.getByRole('button', { name: 'Editar' }))
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))

    await waitFor(() => expect(lecturas()).toBe(2))
  })

  it('vuelve a pedir la lista tras borrar', async () => {
    await montar()

    fireEvent.click(screen.getByRole('button', { name: 'Borrar' }))

    await waitFor(() => expect(lecturas()).toBe(2))
  })
})
