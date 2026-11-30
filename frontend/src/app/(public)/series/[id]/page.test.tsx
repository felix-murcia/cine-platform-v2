import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '@/lib/api'
import SeriePage from './page'

vi.mock('@/lib/api', () => ({ apiClient: { get: vi.fn() } }))
vi.mock('@/components/SerieDetailClient', () => ({
  default: ({ initialSerie }: { initialSerie: { name: string } }) => <h1>{initialSerie.name}</h1>,
}))

const mockGet = vi.mocked(apiClient.get)

const mostrar = () =>
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <SeriePage params={{ id: 's1' }} />
    </QueryClientProvider>,
  )

describe('ficha de serie con sesión (hallazgo 124)', () => {
  beforeEach(() => {
    mockGet.mockReset()
  })

  it('pide la serie desde el navegador, con la sesión', async () => {
    mockGet.mockResolvedValue({ id: 's1', name: 'Dark' })

    mostrar()

    expect(await screen.findByRole('heading', { name: 'Dark' })).toBeTruthy()
    expect(mockGet).toHaveBeenCalledWith('/catalog/series/s1')
  })

  it('avisa si la serie no existe', async () => {
    mockGet.mockRejectedValue(new Error('API error 404: '))

    mostrar()

    expect(await screen.findByText('Serie no encontrada')).toBeTruthy()
  })
})
