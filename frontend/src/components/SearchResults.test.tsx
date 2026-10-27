import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { SearchResults } from '@/components/SearchResults'

describe('SearchResults', () => {
  it('renderiza resultados de búsqueda', () => {
    const results = [
      { id: '1', title: 'Matrix', poster: '/m1.jpg', year: 1999, genre: 'Sci-Fi' },
      { id: '2', title: 'Matrix Reloaded', poster: '/m2.jpg', year: 2003, genre: 'Acción' },
    ]

    render(<SearchResults results={results} query="matrix" />)

    expect(screen.getByText('Resultados para "matrix"')).toBeInTheDocument()
    expect(screen.getByText('Matrix')).toBeInTheDocument()
    expect(screen.getByText('Matrix Reloaded')).toBeInTheDocument()
  })

  it('muestra mensaje cuando no hay resultados', () => {
    render(<SearchResults results={[]} query="inexistente" />)

    expect(screen.getByText(/no se encontraron resultados/i)).toBeInTheDocument()
  })

  it('no renderiza nada con query vacío', () => {
    const { container } = render(<SearchResults results={[]} query="" />)

    expect(container.firstChild).toBeNull()
  })
})
