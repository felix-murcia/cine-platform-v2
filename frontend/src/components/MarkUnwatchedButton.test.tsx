import { describe, it, expect, vi, beforeEach } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { MarkUnwatchedButton } from './MarkUnwatchedButton'

vi.mock('@/lib/api', () => ({ apiClient: { get: vi.fn(), delete: vi.fn() } }))

const get = vi.mocked(apiClient.get)
const remove = vi.mocked(apiClient.delete)
const name = 'Marcar como no vista'

const renderButton = () =>
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MarkUnwatchedButton movieId="m1" />
    </QueryClientProvider>,
  )

beforeEach(() => {
  vi.clearAllMocks()
})

describe('MarkUnwatchedButton', () => {
  it('desmarca una película vista y desaparece', async () => {
    get.mockResolvedValueOnce({ is_completed: true }).mockRejectedValue(new Error('404'))
    remove.mockResolvedValue(undefined)
    renderButton()

    fireEvent.click(await screen.findByRole('button', { name }))

    await waitFor(() => expect(screen.queryByRole('button', { name })).toBeNull())
    expect(remove).toHaveBeenCalledWith('/player/progress/me/movie/m1')
  })

  it('no aparece si la película no está vista', async () => {
    get.mockResolvedValue({ is_completed: false })
    renderButton()

    await waitFor(() => expect(get).toHaveBeenCalledWith('/player/progress/me/movie/m1'))
    expect(screen.queryByRole('button', { name })).toBeNull()
  })

  it('avisa si no se puede desmarcar', async () => {
    get.mockResolvedValue({ is_completed: true })
    remove.mockRejectedValue(new Error('500'))
    renderButton()

    fireEvent.click(await screen.findByRole('button', { name }))

    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo')
  })
})
