import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { trailerEmbedUrl } from '@/lib/trailer'
import { TrailerButton } from './TrailerButton'

const watch = 'https://www.youtube.com/watch?v=abc123'

describe('trailerEmbedUrl', () => {
  it('convierte un enlace de visionado o un identificador en uno incrustable', () => {
    const embed = 'https://www.youtube.com/embed/abc123?rel=0'
    expect(trailerEmbedUrl(watch)).toBe(embed)
    expect(trailerEmbedUrl('abc123')).toBe(embed)
  })

  it('respeta una URL ya incrustable y devuelve null sin tráiler', () => {
    expect(trailerEmbedUrl('https://video.test/embed/x')).toBe('https://video.test/embed/x')
    expect(trailerEmbedUrl(null)).toBeNull()
  })
})

describe('TrailerButton', () => {
  it('abre el tráiler con la atribución a TMDB, avisa y se cierra con Escape', () => {
    const onOpen = vi.fn()
    render(<TrailerButton url={watch} title="Matrix" onOpen={onOpen} />)
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Tráiler' }))

    expect(onOpen).toHaveBeenCalled()
    expect(screen.getByTitle('Tráiler de Matrix')).toHaveAttribute(
      'src',
      'https://www.youtube.com/embed/abc123?rel=0'
    )
    expect(screen.getByRole('dialog')).toHaveTextContent('TMDB')

    fireEvent.keyDown(document, { key: 'Escape' })
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('no muestra botón sin tráiler', () => {
    render(<TrailerButton url={null} />)
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
  })
})
