import { describe, it, expect, vi, beforeEach } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { WatchedToggle } from './WatchedToggle'

vi.mock('@/lib/api', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
}))

const get = vi.mocked(apiClient.get)
const post = vi.mocked(apiClient.post)
const remove = vi.mocked(apiClient.delete)

const renderToggle = () =>
  render(
    <QueryClientProvider client={new QueryClient()}>
      <WatchedToggle movieId="m1" />
    </QueryClientProvider>,
  )

const toggle = (pressed: boolean) =>
  screen.findByRole('button', { name: 'Vista', pressed })

beforeEach(() => {
  vi.clearAllMocks()
})

describe('WatchedToggle', () => {
  it('desactiva la marca de una película vista', async () => {
    get.mockResolvedValueOnce({ is_completed: true }).mockRejectedValue(new Error('404'))
    remove.mockResolvedValue(undefined)
    renderToggle()

    fireEvent.click(await toggle(true))

    expect(await toggle(false)).toBeEnabled()
    expect(remove).toHaveBeenCalledWith('/player/progress/me/movie/m1')
  })

  it('activa la marca de una película nunca empezada', async () => {
    get.mockRejectedValueOnce(new Error('404')).mockResolvedValue({ is_completed: true })
    post.mockResolvedValue(undefined)
    renderToggle()
    await waitFor(async () => expect(await toggle(false)).toBeEnabled())

    fireEvent.click(await toggle(false))

    expect(await toggle(true)).toBeInTheDocument()
    expect(post).toHaveBeenCalledWith('/player/progress', {
      media_type: 'movie',
      media_id: 'm1',
      is_completed: true,
    })
  })

  it('se marca solo cuando el reproductor la da por vista', async () => {
    get.mockRejectedValue(new Error('404'))
    const client = new QueryClient()
    const view = (saved?: { is_completed: boolean }) => (
      <QueryClientProvider client={client}>
        <WatchedToggle movieId="m1" saved={saved} />
      </QueryClientProvider>
    )
    const { rerender } = render(view())
    await waitFor(async () => expect(await toggle(false)).toBeEnabled())

    rerender(view({ is_completed: true }))

    expect(await toggle(true)).toBeInTheDocument()
  })

  it('avisa si no se puede cambiar', async () => {
    get.mockResolvedValue({ is_completed: true })
    remove.mockRejectedValue(new Error('500'))
    renderToggle()

    fireEvent.click(await toggle(true))

    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo')
  })
})
