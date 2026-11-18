import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import AdminPage from './page'
import { apiClient } from '@/lib/api'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
  },
}))

vi.mock('next/link', () => ({
  default: ({ href, children, ...props }: React.ComponentProps<'a'>) => (
    <a href={String(href)} {...props}>
      {children}
    </a>
  ),
}))

const mockGet = vi.mocked(apiClient.get)

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <AdminPage />
    </QueryClientProvider>,
  )
}

describe('Panel de administración', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGet.mockImplementation(async (url: string) => {
      if (url.startsWith('/catalog/movies')) {
        return { items: [], total: 380, limit: 1, offset: 0 }
      }
      if (url.startsWith('/catalog/series')) {
        return { items: [], total: 9, limit: 1, offset: 0 }
      }
      if (url.startsWith('/users')) {
        return { items: [], total: 127, limit: 20, offset: 0 }
      }
      throw new Error(`Petición inesperada: ${url}`)
    })
  })

  it('muestra las estadísticas reales devueltas por la API', async () => {
    renderPage()

    expect(await screen.findByText('380')).toBeInTheDocument()
    expect(screen.getByText('9')).toBeInTheDocument()
    expect(screen.getByText('127')).toBeInTheDocument()
  })

  it('no muestra cifras ni servicios inventados', async () => {
    renderPage()

    await screen.findByText('380')

    expect(screen.queryByText('142')).not.toBeInTheDocument()
    expect(screen.queryByText('38')).not.toBeInTheDocument()
    expect(screen.queryByText('1210')).not.toBeInTheDocument()
    expect(screen.queryByText('Transmission')).not.toBeInTheDocument()
    expect(screen.queryByText('Jobs activos')).not.toBeInTheDocument()
  })
})
