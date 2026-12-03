import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { VideoPlayer } from './VideoPlayer'
import { CastRow, Synopsis } from './MediaDetails'

vi.mock('./WatchedToggle', () => ({ WatchedToggle: () => null }))
vi.mock('@/lib/api', () => ({ apiClient: { get: vi.fn(), post: vi.fn(() => Promise.resolve()) } }))
vi.mock('./LikeButton', () => ({ LikeButton: () => <button>Me gusta</button> }))
vi.mock('./WatchlistButton', () => ({ WatchlistButton: () => <button>Guardar</button> }))

const antes = (a: Element, b: Element) =>
  Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)

describe('distribución del reproductor (hallazgo 127)', () => {
  const montar = () =>
    render(
      <VideoPlayer streamUrl="/s?token=t" mediaId="m1">
        <h1>Matrix</h1>
      </VideoPlayer>,
    )

  it('pone el título entre el vídeo y las acciones, fuera del área táctil del vídeo', () => {
    montar()
    const titulo = screen.getByRole('heading', { name: 'Matrix' })
    const acciones = screen.getByRole('group', { name: 'Acciones' })

    expect(antes(screen.getByTestId('video-player'), titulo)).toBe(true)
    expect(antes(titulo, acciones)).toBe(true)
    expect(screen.getByTestId('video-wrapper').contains(acciones)).toBe(false)
  })

  it('los controles de subtítulos se despliegan y se pliegan', () => {
    montar()
    const boton = screen.getByRole('button', { name: 'Subtítulos' })
    expect(screen.queryByRole('button', { name: '+0.5s' })).toBeNull()

    fireEvent.click(boton)
    expect(boton.getAttribute('aria-expanded')).toBe('true')
    expect(screen.getByRole('button', { name: '+0.5s' })).toBeTruthy()

    fireEvent.click(boton)
    expect(screen.queryByRole('button', { name: '+0.5s' })).toBeNull()
  })

  it('la sinopsis larga se amplía con «Ver más»', () => {
    render(<Synopsis text={'palabra '.repeat(60)} />)
    const boton = screen.getByRole('button', { name: 'Ver más' })

    fireEvent.click(boton)

    expect(boton.textContent).toBe('Ver menos')
    expect(boton.getAttribute('aria-expanded')).toBe('true')
  })

  it('la sinopsis corta no ofrece ampliarse', () => {
    render(<Synopsis text="Breve." />)
    expect(screen.queryByRole('button')).toBeNull()
  })

  it('el reparto muestra las iniciales de cada persona', () => {
    render(<CastRow names={['Keanu Reeves', 'Cher']} />)

    expect(screen.getAllByRole('listitem').map((li) => li.textContent)).toEqual([
      'KRKeanu Reeves',
      'CCher',
    ])
  })
})
