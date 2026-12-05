import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import MovieDetailPage from './page'

vi.mock('@tanstack/react-query', () => ({
  useQuery: ({ queryKey }: { queryKey: string[] }) => ({
    isLoading: false,
    data: queryKey[0] === 'movie' ? { id: 'm1', title: 'Matrix', year: 1999 } : undefined,
  }),
}))
vi.mock('@/hooks/useStreamSource', () => ({
  useStreamSource: () => ({ isLoading: false, data: { stream_url: '/s' } }),
}))
vi.mock('@/stores/authStore', () => ({
  useAuthStore: () => ({ user: null, isLoading: false }),
}))
vi.mock('@/components/VideoPlayer', () => ({
  VideoPlayer: ({ children }: { children: React.ReactNode }) => (
    <>
      <div data-testid="trailer" />
      {children}
    </>
  ),
}))
vi.mock('@/components/CommentList', () => ({ CommentList: () => null }))

const antes = (a: Element, b: Element) =>
  Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)

describe('ficha de película', () => {
  it('pone el título entre «Catálogo» y el tráiler', () => {
    render(<MovieDetailPage params={{ id: 'm1' }} />)
    const titulo = screen.getByRole('heading', { level: 1, name: 'Matrix' })

    expect(antes(screen.getByRole('link', { name: '← Catálogo' }), titulo)).toBe(true)
    expect(antes(titulo, screen.getByTestId('trailer'))).toBe(true)
  })

  it('pone los datos de la película entre el título y el tráiler', () => {
    render(<MovieDetailPage params={{ id: 'm1' }} />)
    const titulo = screen.getByRole('heading', { level: 1, name: 'Matrix' })
    const año = screen.getByText('1999')

    expect(antes(titulo, año)).toBe(true)
    expect(antes(año, screen.getByTestId('trailer'))).toBe(true)
  })
})
